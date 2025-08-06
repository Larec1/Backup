import requests
import json
import time
import os
from tqdm import tqdm
import urllib3

# Отключаю предупреждения о неверифицированных SSL-соединениях (вечно выскакивает ошибка HTTPSConnectionPool(host='cloud-api.yandex.net', port=443): Max retries exceeded with url: /v1/disk/resources?path=%2FPython-123 (Caused by SSLError(SSLCertVerificationError(1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: unable to get local issuer certificate (_ssl.c:1016)'))))
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)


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
        # Добавляю параметр для отключения проверки SSL
        self.verify_ssl = False

    def get_cat_image(self):
        try:
            print("Пытаюсь получить картинку с котиком...")
            response = requests.get(self.api_url, verify=self.verify_ssl)
            response.raise_for_status()
            print("Картинка успешно получена!")
            return response.content
        except requests.exceptions.RequestException as e:
            print(f"Ошибка при получении картинки: {e}")
            return None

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
        except Exception as e:
            print(f"Ошибка при создании папки: {e}")

    def upload_to_yandex(self, image_data):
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
            
            print("Начинаю загрузку на Яндекс.Диск...")
            with tqdm(total=len(image_data), unit='B', unit_scale=True, desc="Загрузка") as pbar:
                response = requests.put(href, data=image_data, verify=self.verify_ssl)
                pbar.update(len(image_data))
            
            if response.status_code == 201:
                print("Файл успешно загружен!")
                file_size = len(image_data)
                self.file_info.append({
                    "file_name": file_name,
                    "size": file_size,
                    "status": "uploaded"
                })
            else:
                print(f"Ошибка при загрузке: {response.status_code}")
                self.file_info.append({
                    "file_name": file_name,
                    "size": 0,
                    "status": "failed"
                })
        except Exception as e:
            print(f"Ошибка при загрузке на Яндекс.Диск: {e}")
            self.file_info.append({
                "file_name": file_name,
                "size": 0,
                "status": "error"
            })

    def save_file_info(self):
        try:
            print("Сохраняю информацию о файлах...")
            with open("file_info.json", "w", encoding='utf-8') as f:
                json.dump(self.file_info, f, indent=4, ensure_ascii=False)
            print("Информация сохранена в file_info.json")
        except Exception as e:
            print(f"Ошибка при сохранении информации: {e}")

    def run(self):
        print("Начинаю процесс резервного копирования...")
        self.create_yandex_folder()
        
        image_data = self.get_cat_image()
        if image_data:
            self.upload_to_yandex(image_data)
            self.save_file_info()
        
        print("Готово!")


def main():
    print("=== Программа резервного копирования картинок котиков ===")
    print("Пожалуйста, введите данные:")
    
    text = input("Текст для картинки: ")
    yandex_token = input("Токен Яндекс.Диска: ")
    
    print("\nНачинаю работу...")
    time.sleep(1)
    
    downloader = CatImageDownloader(text, yandex_token)
    downloader.run()


if __name__ == "__main__":
    main()