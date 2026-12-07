## Задание 1

```
1. Создать бакет Object Storage и разместить в нём файл с картинкой:

 - Создать бакет в Object Storage с произвольным именем (например, _имя_студента_дата_).
 - Положить в бакет файл с картинкой.
 - Сделать файл доступным из интернета.
 
2. Создать группу ВМ в public подсети фиксированного размера с шаблоном LAMP и веб-страницей, содержащей ссылку на картинку из бакета:

 - Создать Instance Group с тремя ВМ и шаблоном LAMP. Для LAMP рекомендуется использовать `image_id = fd827b91d99psvq5fjit`.
 - Для создания стартовой веб-страницы рекомендуется использовать раздел `user_data` в [meta_data](https://cloud.yandex.ru/docs/compute/concepts/vm-metadata).
 - Разместить в стартовой веб-странице шаблонной ВМ ссылку на картинку из бакета.
 - Настроить проверку состояния ВМ.
 
3. Подключить группу к сетевому балансировщику:

 - Создать сетевой балансировщик.
 - Проверить работоспособность, удалив одну или несколько ВМ.
4. (дополнительно)* Создать Application Load Balancer с использованием Instance group и проверкой состояния.

Полезные документы:

- [Compute instance group](https://registry.terraform.io/providers/yandex-cloud/yandex/latest/docs/resources/compute_instance_group).
- [Network Load Balancer](https://registry.terraform.io/providers/yandex-cloud/yandex/latest/docs/resources/lb_network_load_balancer).
- [Группа ВМ с сетевым балансировщиком](https://cloud.yandex.ru/docs/compute/operations/instance-groups/create-with-balancer).
```

1. Файл, доступный из интернета:

   https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.png


2. Стартовая веб-страница с ссылкой на файл:

   ```
   $ curl -i http://51.250.10.64/
   HTTP/1.1 200 OK
   Date: Mon, 07 Dec 2026 16:08:56 GMT
   Server: Apache/2.4.29 (Ubuntu)
   Last-Modified: Mon, 07 Dec 2026 16:01:22 GMT
   ETag: "43e-6620d56543500"
   Accept-Ranges: bytes
   Content-Length: 1086
   Vary: Accept-Encoding
   Content-Type: text/html
   
   <!doctype html>
   <html lang="ru">
   <head>
     <meta charset="utf-8">
     <meta name="viewport" content="width=device-width, initial-scale=1">
     <title>Yandex Cloud LAMP</title>
     <style>
       body { font-family: Arial, sans-serif; max-width: 900px; margin: 3rem auto; padding: 0       1rem; color: #172b4d; }
       img { display: block; width: 100%; max-width: 800px; height: auto; border-radius: 16px;       margin-top: 1.5rem; }
       code { background: #eef3f8; padding: .2rem .4rem; border-radius: 4px; }
     </style>
   </head>
   <body>
     <h1>Yandex Cloud: LAMP Instance Group</h1>
     <p>Эта страница размещена на одной из виртуальных машин группы из трёх ВМ.</p>
     <p>Изображение загружается из публичного бакета Object Storage:</p>
     <img src="https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.      png" alt="Yandex Cloud LAMP homework illustration">
     <p>Image URL: <code>https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/      images/demo.png</code></p>
   </body>
   </html>
   ```

3. Проверка сетевого балансировщика

   Список ВМ в группе:
   
   ```
   $ yc compute instance-group list-instances lamp-instance-group
   +----------------------+------------+---------------+---------------+----------------------   +----------------+
   |     INSTANCE ID      |    NAME    |  EXTERNAL IP  |  INTERNAL IP  |        STATUS        |    STATUS MESSAGE |
   +----------------------+------------+---------------+---------------+----------------------   +----------------+
   | fhmr750fgpfctbvh3a1v | lamp-web-1 | 89.169.142.90 | 192.168.10.25 | RUNNING_ACTUAL    [13m] |                |
   | fhmb6rg3suscsmkjvet5 | lamp-web-2 | 89.169.151.85 | 192.168.10.7  | RUNNING_ACTUAL    [11m] |                |
   | fhm2avglmhmmqakr3hmk | lamp-web-3 | 51.250.78.248 | 192.168.10.3  | RUNNING_ACTUAL    [9m]  |                |
   +----------------------+------------+---------------+---------------+----------------------   +----------------+
   ```
   
   Удаление одной ноды, создание новой, и проверка доступности страницы и файла:

   ```
   $ yc compute instance-group delete-instances lamp-instance-group --instance-ids fhm2avglmhmmqakr3hmk --create-another
   done (1m5s)

   $ yc compute    instance-group list-instances lamp-instance-group

   +----------------------+------------+---------------+---------------+-----------------------   +----------------+
   |     INSTANCE ID      |    NAME    |  EXTERNAL IP  |  INTERNAL IP  |           STATUS         | STATUS MESSAGE |
   +----------------------+------------+---------------+---------------+-----------------------   +----------------+
   | fhmr750fgpfctbvh3a1v | lamp-web-1 | 89.169.142.90 | 192.168.10.25 | RUNNING_ACTUAL    [19m]  |                |
   | fhmb6rg3suscsmkjvet5 | lamp-web-2 | 89.169.151.85 | 192.168.10.7  | RUNNING_ACTUAL    [17m]  |                |
   | fhm633a3qatad0p6scao | lamp-web-4 | 62.84.127.123 | 192.168.10.9  | CHECKING_HEALTH    [24s] |                |
   +----------------------+------------+---------------+---------------+-----------------------   +----------------+
   
   $ curl -i    http://51.250.10.64/
   HTTP/1.1 200 OK
   Date: Mon, 07 Dec 2026 16:20:56 GMT
   Server: Apache/2.4.29 (Ubuntu)
   Last-Modified: Mon, 07 Dec 2026 16:01:22 GMT
   ETag: "43e-6620d56543500"
   Accept-Ranges: bytes
   Content-Length: 1086
   Vary: Accept-Encoding
   Content-Type: text/html
   
   <!doctype html>
   <html lang="ru">
   <head>
     <meta charset="utf-8">
     <meta name="viewport" content="width=device-width, initial-scale=1">
     <title>Yandex Cloud LAMP</title>
     <style>
       body { font-family: Arial, sans-serif; max-width: 900px; margin: 3rem auto; padding: 0    1rem; color: #172b4d; }
       img { display: block; width: 100%; max-width: 800px; height: auto; border-radius: 16px;    margin-top: 1.5rem; }
       code { background: #eef3f8; padding: .2rem .4rem; border-radius: 4px; }
     </style>
   </head>
   <body>
     <h1>Yandex Cloud: LAMP Instance Group</h1>
     <p>Эта страница размещена на одной из виртуальных машин группы из трёх ВМ.</p>
     <p>Изображение загружается из публичного бакета Object Storage:</p>
     <img src="https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.   png" alt="Yandex Cloud LAMP homework illustration">
     <p>Image URL: <code>https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/   images/demo.png</code></p>
   </body>
   </html>

   $ wget    https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.png
   --2026-12-07 19:21:06--  https://storage.yandexcloud.net/   e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.png
   Resolving storage.yandexcloud.net (storage.yandexcloud.net)... 213.180.193.243, 2a02:6b8::1d9
   Connecting to storage.yandexcloud.net (storage.yandexcloud.net)|213.180.193.243|:443...    connected.
   HTTP request sent, awaiting response... 200 OK
   Length: 1509 (1.5K) [image/png+xml]
   Saving to: ‘demo.png’
   
   demo.png                                              100%   [============================================================================================   =============================>]   1.47K  --.-KB/s    in 0s      
   
   2026-12-07 19:21:06 (17.2 MB/s) - ‘demo.png’ saved [1509/1509]
   ```