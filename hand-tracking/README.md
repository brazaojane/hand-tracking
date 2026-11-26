# Hand Tracking

**Real-time Computer Vision**

Aplicação desktop para demonstrar detecção de até duas mãos pela webcam, com
rastreamento de 21 pontos por mão, identificação de lateralidade e contagem de
dedos levantados. A janela abre com a câmera desligada.

## Funcionalidades

- Prévia espelhada, redimensionável e com a proporção original do vídeo.
- Contagem de mãos e de dedos por lateralidade e no total (0 a 10), FPS de
  captura e processamento e estado da câmera.
- Botões para iniciar, parar e encerrar, com opção de ocultar os landmarks
  durante a captura.
- Processamento local em memória, sem gravação de imagens ou transmissão.

## Executar no Windows

Use Python 3.12 de 64 bits. Execute os comandos no PowerShell, na pasta que
contém `app.py` e `requirements.txt`. Em um clone do repositório, essa é a
subpasta `hand-tracking`.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Use **Iniciar câmera** para abrir a webcam padrão (índice 0). Se a abertura
falhar, verifique a conexão da webcam, se outro aplicativo está usando o
dispositivo e se o Windows permite acesso à câmera para aplicativos de desktop.

Execute os testes com:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Tecnologias

| Tecnologia | Versão | Uso |
| --- | --- | --- |
| Python | 3.12 x64 | Execução no Windows |
| PySide6 | 6.8.3 | Interface e thread de captura |
| OpenCV (`opencv-contrib-python`) | 4.11.0.86 | Captura e conversão de quadros |
| MediaPipe | 0.10.21 | Rastreamento via `mp.solutions.hands` |
| NumPy | 1.26.4 | Arrays de imagem compatíveis com OpenCV e MediaPipe |

A versão do MediaPipe foi fixada para preservar a API legada Hands. O pacote
`opencv-contrib-python` fornece o módulo `cv2` e é uma dependência do
MediaPipe. Instalar outra distribuição OpenCV no mesmo ambiente pode causar
conflitos.

## Estrutura

```text
app.py                  Inicialização do Qt
core/camera_worker.py   Captura, processamento contínuo e controle da thread
core/hand_tracker.py    Detecção, lateralidade, totais e desenho
core/finger_counter.py  Comparação de coordenadas por mão
ui/main_window.py       Janela, prévia e controles
ui/styles.qss           Tema escuro
tests/                  Testes automatizados
requirements.txt        Versões fixadas das dependências diretas e transitivas
.gitignore              Exclusões da .venv e dos caches Python
```

## Como funciona

O OpenCV captura e espelha o quadro. O MediaPipe recebe uma imagem RGB e
detecta até duas mãos. Para quatro dedos, a ponta precisa estar acima da
articulação intermediária no eixo Y. Para o polegar, compara-se a ponta com
a articulação anterior no eixo X, com o sentido definido pela lateralidade
da mão na imagem espelhada.

A thread de captura mantém somente o quadro mais recente para a interface. A
prévia e os indicadores usam o mesmo quadro. O FPS é calculado entre quadros
processados, incluindo tempo de captura. Ao parar, o worker encerra o
rastreador e libera a webcam antes de permitir uma nova abertura.

## Limitações conhecidas

- O contador usa eixos da imagem. Inclinar, inverter ou virar a mão, ocultar
  dedos ou aproximar o polegar da palma pode alterar o resultado.
- Uma lateralidade incorreta afeta o polegar e o indicador individual. Se o
  detector atribuir a mesma lateralidade a duas mãos, ambas entram no total e
  no mesmo indicador.
- O OpenCV pode retornar a mesma falha de abertura para falta de permissão,
  dispositivo indisponível ou ocupado. A interface orienta sobre essas causas.
- A interrupção aguarda o retorno da chamada em andamento do driver. Um driver
  travado pode atrasar o fechamento da câmera.

## Capturas de tela

Espaço reservado para a tela inicial e uma demonstração com duas mãos.
