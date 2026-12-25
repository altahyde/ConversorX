# ConversorX

Aplicativo desktop para Windows, feito em Python, para converter imagens em lote. Os arquivos sao processados localmente no computador; nao ha envio para um servidor.

## Formatos

- Entrada: PNG, JPG/JPEG, WEBP, BMP e TIFF.
- Saida: PNG, JPG, WEBP, BMP e TIFF.
- Imagens com transparencia convertidas para JPG ou BMP recebem fundo branco.
- Os arquivos convertidos recebem o sufixo `_convertido`; arquivos existentes nao sao sobrescritos.

## Executar pelo Python

Requer Python 3.9 ou superior.

```powershell
py -3 -m pip install -r requirements.txt
py -3 app.py
```

## Gerar o executavel

No Windows, execute `build_exe.bat` na pasta do projeto. O arquivo sera criado em `dist\ConversorX.exe`.

O executavel pode ser copiado para outro computador Windows sem instalar Python. A primeira geracao requer acesso a internet para instalar as dependencias.

## Testes

```powershell
py -3 -m unittest discover -s tests
```
