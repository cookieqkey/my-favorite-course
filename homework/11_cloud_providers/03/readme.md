## Задание 1

```
1. С помощью ключа в KMS необходимо зашифровать содержимое бакета:

 - создать ключ в KMS;
 - с помощью ключа зашифровать содержимое бакета, созданного ранее.
```

*создать ключ в KMS:*

```
$ yc kms symmetric-key list
+----------------------+----------------------------------+----------------------+-------------------+---------------------+--------+
|          ID          |               NAME               |  PRIMARY VERSION ID  | DEFAULT ALGORITHM |     CREATED AT      | STATUS |
+----------------------+----------------------------------+----------------------+-------------------+---------------------+--------+
| abjfn8lq69nbe16dicqn | lamp-homework-object-storage-key | abj6kq8snsp5cqon33um | AES_256           | 2026-12-08 12:32:17 | ACTIVE |
+----------------------+----------------------------------+----------------------+-------------------+---------------------+--------+
```

*с помощью ключа зашифровать содержимое бакета, созданного ранее:*

попытка загрузки по ссылке на зашифрованный файл без подписи:

```
$ curl https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.png
<?xml version="1.0" encoding="UTF-8"?>
<Error><Code>AccessDenied</Code><Message>Access Denied</Message><Resource>/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.png</Resource><RequestId>a26a0b554cdb33bb</RequestId></Error
```

попытка загрузки по подписанной ссылке:

```
$ curl "https://storage.yandexcloud.net/e8c09e17-58cd-4423-b456-b0bae6b231ce/images/demo.png?X-Amz-Algorithm=AWS4-HMAC-SHA256&X-Amz-Credential=YCAJEC7DFSjA2G35Bw1KEt-3x%2F20261208%2Fru-central1%2Fs3%2Faws4_request&X-Amz-Date=20261208T134920Z&X-Amz-Expires=3600&X-Amz-Signature=a2d53a4c90fccaf2315bc2ba5d40835ed23b62237d4eee878c2c09e525c3dda8&X-Amz-SignedHeaders=host&response-content-disposition=attachment" -o demo.png

% Total    % Received % Xferd  Average Speed  Time    Time    Time   Current
                                 Dload  Upload  Total   Spent   Left   Speed
100   1509 100   1509   0      0  16163      0

$ file demo.png 
demo.png: PNG image data, 190 x 43, 8-bit/color RGBA, non-interlaced
```
