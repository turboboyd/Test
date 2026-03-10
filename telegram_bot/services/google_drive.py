from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
import io
import os
from datetime import date
from typing import Optional, Tuple
from config import config

SCOPES = [
    'https://www.googleapis.com/auth/drive',
    'https://www.googleapis.com/auth/spreadsheets'
]

class GoogleDriveService:
    def __init__(self):
        self.creds = Credentials.from_service_account_file(
            config.GOOGLE_CREDENTIALS_FILE, 
            scopes=SCOPES
        )
        self.drive_service = build('drive', 'v3', credentials=self.creds)
        self.sheets_service = build('sheets', 'v4', credentials=self.creds)
        self.root_folder_id = config.GOOGLE_DRIVE_ROOT_FOLDER_ID
    
    def _find_folder(self, name: str, parent_id: str) -> Optional[str]:
        """Поиск папки по имени в родительской папке"""
        query = f"name='{name}' and '{parent_id}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
        results = self.drive_service.files().list(q=query, fields="files(id, name)").execute()
        files = results.get('files', [])
        return files[0]['id'] if files else None
    
    def _create_folder(self, name: str, parent_id: str) -> str:
        """Создание папки"""
        file_metadata = {
            'name': name,
            'mimeType': 'application/vnd.google-apps.folder',
            'parents': [parent_id]
        }
        folder = self.drive_service.files().create(body=file_metadata, fields='id').execute()
        return folder['id']
    
    def _get_or_create_folder(self, name: str, parent_id: str) -> str:
        """Получить или создать папку"""
        folder_id = self._find_folder(name, parent_id)
        if not folder_id:
            folder_id = self._create_folder(name, parent_id)
        return folder_id
    
    def _find_spreadsheet(self, name: str, parent_id: str) -> Optional[str]:
        """Поиск Excel файла по имени"""
        query = f"name='{name}' and '{parent_id}' in parents and mimeType='application/vnd.google-apps.spreadsheet' and trashed=false"
        results = self.drive_service.files().list(q=query, fields="files(id, name)").execute()
        files = results.get('files', [])
        return files[0]['id'] if files else None
    
    def _create_spreadsheet(self, name: str, parent_id: str) -> str:
        """Создание Google Sheets файла"""
        file_metadata = {
            'name': name,
            'mimeType': 'application/vnd.google-apps.spreadsheet',
            'parents': [parent_id]
        }
        spreadsheet = self.drive_service.files().create(body=file_metadata, fields='id').execute()
        spreadsheet_id = spreadsheet['id']
        
        # Добавляем заголовки
        headers = [['Фамилия и имя', 'Ссылка на папку', 'Описание работ']]
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range='A1:C1',
            valueInputOption='RAW',
            body={'values': headers}
        ).execute()
        
        return spreadsheet_id
    
    def _get_or_create_spreadsheet(self, name: str, parent_id: str) -> str:
        """Получить или создать Excel файл"""
        file_id = self._find_spreadsheet(name, parent_id)
        if not file_id:
            file_id = self._create_spreadsheet(name, parent_id)
        return file_id
    
    def get_folder_structure(self, object_name: str, report_date: date, employee_name: str) -> Tuple[str, str, str, str]:
        """
        Создает или получает структуру папок:
        Объект -> Фото отчёт -> Дата -> Сотрудник
        Объект -> Excel отчёт -> Файл даты
        
        Возвращает: (photo_folder_id, excel_folder_id, spreadsheet_id, employee_folder_id)
        """
        date_str = report_date.strftime("%d.%m.%Y")
        
        # Объект
        object_folder_id = self._get_or_create_folder(object_name, self.root_folder_id)
        
        # Фото отчёт
        photo_report_folder_id = self._get_or_create_folder("Фото отчёт", object_folder_id)
        
        # Дата в фото отчёте
        date_folder_id = self._get_or_create_folder(date_str, photo_report_folder_id)
        
        # Папка сотрудника
        employee_folder_id = self._get_or_create_folder(employee_name, date_folder_id)
        
        # Excel отчёт
        excel_folder_id = self._get_or_create_folder("Excel отчёт", object_folder_id)
        
        # Excel файл за дату
        spreadsheet_name = f"{date_str}.xlsx"
        spreadsheet_id = self._get_or_create_spreadsheet(spreadsheet_name, excel_folder_id)
        
        return photo_report_folder_id, excel_folder_id, spreadsheet_id, employee_folder_id
    
    def upload_photo(self, folder_id: str, photo_bytes: bytes, filename: str) -> str:
        """Загрузка фото на Google Drive"""
        file_metadata = {
            'name': filename,
            'parents': [folder_id]
        }
        media = MediaIoBaseUpload(io.BytesIO(photo_bytes), mimetype='image/jpeg')
        file = self.drive_service.files().create(
            body=file_metadata, 
            media_body=media, 
            fields='id,webViewLink'
        ).execute()
        return file.get('webViewLink', '')
    
    def get_folder_link(self, folder_id: str) -> str:
        """Получить ссылку на папку"""
        return f"https://drive.google.com/drive/folders/{folder_id}"
    
    def add_report_to_sheet(self, spreadsheet_id: str, employee_name: str, folder_link: str, description: str) -> int:
        """
        Добавить новую строку в Excel файл
        Возвращает номер строки
        """
        # Получаем текущие данные
        result = self.sheets_service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range='A:C'
        ).execute()
        values = result.get('values', [])
        
        # Номер новой строки (с учетом заголовка)
        new_row = len(values) + 1
        
        # Добавляем данные
        row_data = [[employee_name, folder_link, description]]
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f'A{new_row}:C{new_row}',
            valueInputOption='RAW',
            body={'values': row_data}
        ).execute()
        
        return new_row
    
    def update_description_in_sheet(self, spreadsheet_id: str, row_number: int, new_description: str):
        """Обновить описание в существующей строке"""
        self.sheets_service.spreadsheets().values().update(
            spreadsheetId=spreadsheet_id,
            range=f'C{row_number}',
            valueInputOption='RAW',
            body={'values': [[new_description]]}
        ).execute()
    
    def find_employee_row(self, spreadsheet_id: str, employee_name: str) -> Optional[int]:
        """Найти строку сотрудника в файле"""
        result = self.sheets_service.spreadsheets().values().get(
            spreadsheetId=spreadsheet_id,
            range='A:A'
        ).execute()
        values = result.get('values', [])
        
        for i, row in enumerate(values):
            if row and row[0] == employee_name:
                return i + 1  # +1 потому что индексация с 1
        return None


google_drive_service = GoogleDriveService()
