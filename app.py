import requests
import json
import time
import os
from tqdm import tqdm
import urllib3

class CatImageDownloader:
    def __init__(self, text, yandex_token):
        self.text = text
        self.yandex_token = yandex_token
        self.group_name = "PD-132"  
        self.api_url = f"https://cataas.com/cat/says/{self.text}"
        self.yandex_url = "https://cloud-api.yandex.net/v1/disk/resources"
        self.headers = {
            "Authorization": f"OAuth {self.yandex_token}"
        }
        self.file_info = []
        # Включена проверка SSL по умолчанию
        self.verify_ssl = True
        
        # Загружаем существующие данные, если файл уже есть
        if os.path.exists("file_info.json"):
            try:
                with open("file_info.json", "r", encoding='utf-8') as f:
                    self.file_info = json.load(f)
            except Exception as e:
                print(f"Ошибка при загрузке file_info.json: {e}")

    def get_cat_image(self):
        try:
            print("Пытаюсь получить картинку с котиком...")
            response = requests.get(self.api_url, verify=self.verify_ssl)
            response.raise_for_status()
            
            # Получаем размер файла из заголовков
            file_size = int(response.headers.get('Content-Length', len(response.content)))
            print("Картинка успешно получена!")
            return response.content, file_size
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении картинки: {e}")
            return None, 0

    def create_yandex_folder(self):
        params = {
            "path": f"/{self.group_name}"
        }
        try:
            print("Пытаюсь создать папку на Яндекс.Диске...")
            response = requests.put(
                self.yandex_url,
                headers=self.headers,
                params=params,
                verify=self.verify_ssl
            )
            if response.status_code == 201:
                print("Папка успешно создана!")
            elif response.status_code == 409:
                print("Папка уже существует, продолжаем...")
            else:
                print(f"Что-то пошло не так: {response.json()}")
                return False
            return True
        except Exception as e:
            print(f"Ошибка при создании папки: {e}")
            return False

    def upload_to_yandex(self, image_data, file_size):
        file_name = f"{self.text}.jpg"
        upload_url = f"{self.yandex_url}/upload"
        params = {
            "path": f"/{self.group_name}/{file_name}",
            "overwrite": "true"
        }
        
        try:
            print("Получаю ссылку для загрузки...")
            response = requests.get(
                upload_url,
                headers=self.headers,
                params=params,
                verify=self.verify_ssl
            )
            response.raise_for_status()
            
            href = response.json().get("href")
            if not href:
                print("Не удалось получить ссылку для загрузки")
                return False
            
            print("Начинаю загрузку на Яндекс.Диск...")
            with tqdm(total=file_size, unit='B', unit_scale=True, desc="Загрузка") as pbar:
                response = requests.put(href, data=image_data, verify=self.verify_ssl)
                pbar.update(file_size)
            
            if response.status_code == 201:
                print("Файл успешно загружен!")
                self.file_info.append({
                    "file_name": file_name,
                    "size": file_size,
                    "status": "uploaded"
                })
                return True
            else:
                print(f"Ошибка при загрузке: {response.status_code}")
                self.file_info.append({
                    "file_name": file_name,
                    "size": 0,
                    "status": "failed"
                })
                return False
        except Exception as e:
            print(f"Ошибка при загрузке на Яндекс.Диск: {e}")
            self.file_info.append({
                "file_name": file_name,
                "size": 0,
                "status": "error"
            })
            return False

    def save_file_info(self):
        try:
            print("Сохраняю информацию о файлах...")
            with open("file_info.json", "w", encoding='utf-8') as f:
                json.dump(self.file_info, f, indent=4, ensure_ascii=False)
            print("Информация сохранена в file_info.json")
            return True
        except Exception as e:
            print(f"Ошибка при сохранении информации: {e}")
            return False

    def run(self):
        print("Начинаю процесс резервного копирования...")
        if not self.create_yandex_folder():
            return
        
        image_data, file_size = self.get_cat_image()
        if image_data:
            if not self.upload_to_yandex(image_data, file_size):
                return
            self.save_file_info()
        
        print("Готово!")


def process_multiple_images():
    print("=== Программа резервного копирования картинок котиков ===")
    print("Пожалуйста, введите данные:")
    
    yandex_token = input("Токен Яндекс.Диска: ")
    
    while True:
        text = input("\nВведите текст для картинки (или 'exit' для выхода): ")
        if text.lower() == 'exit':
            break
            
        print("\nНачинаю работу...")
        time.sleep(1)
        
        downloader = CatImageDownloader(text, yandex_token)
        downloader.run()


if __name__ == "__main__":
    process_multiple_images()