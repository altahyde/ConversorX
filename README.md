# ConversorX

Aplicativo desktop para Windows, feito em Python, para converter imagens e vídeos e extrair áudio em lote. Os arquivos sao processados localmente no computador; nao ha envio para um servidor. A janela pode ser redimensionada e aceita arrastar e soltar arquivos.

## Formatos

- Entrada: PNG, JPG/JPEG, WEBP, BMP e TIFF.
- Saida: PNG, JPG, WEBP, BMP e TIFF.
- Imagens com transparencia convertidas para JPG ou BMP recebem fundo branco.
- Vídeos de entrada: MP4, MKV, MOV, AVI, WEBM, WMV, FLV, MPEG/MPG, TS/MTS/M2TS, 3GP, OGV e M4V.
- Saida de vídeo: MP4, MKV, MOV, WEBM e AVI.
- A aba "Extrair áudio" aceita os formatos de vídeo de entrada e salva a primeira faixa de áudio como MP3, M4A (AAC), WAV, FLAC, OGG (Vorbis) ou OPUS.
- Conversao de vídeo exige FFmpeg instalado e disponivel no `PATH` do Windows. A pagina oficial do FFmpeg direciona para builds de Windows; extraia o pacote, adicione a pasta `bin` ao `PATH` e reabra o terminal. Confira com `ffmpeg -version`. FFprobe e opcional e habilita o progresso detalhado durante cada vídeo.
- A conversao de vídeo reencoda video e audio para codecs comuns de cada formato. A extracao salva somente a primeira faixa de áudio; vídeo, legendas e faixas de áudio adicionais nao sao copiados nesta versao.
- Os arquivos convertidos recebem o sufixo `_convertido`; arquivos existentes nao sao sobrescritos.

## Referencias de interface

A organizacao prioriza selecao de origem, fila, configuracoes de formato/destino e progresso em um fluxo compacto, inspirada na clareza de fluxo de trabalho do [HandBrake](https://handbrake.fr/docs/en/latest/introduction/quick-start.html) e na compatibilidade de formatos apresentada pelo [VLC](https://www.videolan.org/vlc/). Tambem considera principios de feedback, consistencia, prevencao de erros e minimalismo das [heuristicas de usabilidade da Nielsen Norman Group](https://www.nngroup.com/articles/ten-usability-heuristics/). O layout e original e nao reutiliza logos ou telas desses produtos.

O conversor de vídeo usa o executavel FFmpeg instalado pelo usuario, sem redistribuir o binario FFmpeg junto ao app. O executavel do ConversorX inclui a interface e as bibliotecas Python, mas o recurso de vídeo precisa do FFmpeg no computador de destino.

## Executar pelo Python

Requer Python 3.9 ou superior.

```powershell
py -3 -m pip install -r requirements.txt
py -3 app.py
```

## Gerar o executavel

No Windows, execute `build_exe.bat` na pasta do projeto. O arquivo sera criado em `dist\ConversorX.exe`. O script inclui os recursos de interface, arrastar e soltar e a identidade visual do ConversorX (logo e icone do aplicativo).

O executavel pode ser copiado para outro computador Windows sem instalar Python. A primeira geracao requer acesso a internet para instalar as dependencias.

O build padrao nao possui assinatura digital, entao o Windows pode exibir um aviso do SmartScreen para o publicador ainda sem reputacao. Para distribuir o app publicamente com identidade verificada, assine o executavel com um certificado Authenticode emitido por uma autoridade confiavel e inclua um carimbo de data/hora. A assinatura nao garante reputacao instantanea; nunca compartilhe nem inclua a chave privada do certificado no repositorio ou no executavel.

## Testes

```powershell
py -3 -m unittest discover -s tests
```
