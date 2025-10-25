from flask import Flask, render_template
from flask_socketio import SocketIO
import cv2
import mediapipe as mp
import numpy as np
import base64
import threading
import csv
import os

# --- Configuração do Flask e SocketIO ---
app = Flask(__name__)
# É essencial que o SECRET_KEY seja definido
app.config['SECRET_KEY'] = 'sua_chave_secreta_aqui' 
# Usamos o 'eventlet' para a concorrência necessária ao SocketIO
socketio = SocketIO(app, async_mode='eventlet') 

# --- Configuração do MediaPipe e Gestos ---
mp_hands = mp.solutions.hands
# Mova a inicialização do Hands para fora da função para evitar recriação
hands = mp_hands.Hands(min_detection_confidence=0.5, min_tracking_confidence=0.5)

# Carrega gestos do CSV
GESTOS_CSV = {}
csv_path = 'dados.csv'
if os.path.exists(csv_path):
    with open(csv_path, encoding='utf-8') as f:
        leitor = csv.DictReader(f)
        for linha in leitor:
            try:
                # Carrega a chave como tuple de inteiros
                dedos = tuple(sorted(int(d) for d in linha['dedos'].split('|') if d))
                GESTOS_CSV[dedos] = linha['mensagem']
            except ValueError:
                print(f"Linha ignorada por formato inválido: {linha}")
else:
    print(f"AVISO: O arquivo '{csv_path}' não foi encontrado.")

def detectar_gesto(landmarks):
    """Lógica para determinar o gesto a partir das landmarks."""
    dedos_estendidos = []
    
    # Lista de IDs das pontas dos dedos: (Indicador: 8, Médio: 12, Anelar: 16, Mínimo: 20)
    for i in [8, 12, 16, 20]:
        # Verifica se a ponta do dedo está acima da articulação inferior
        if landmarks[i].y < landmarks[i - 2].y:
            dedos_estendidos.append(i)
            
    # Verifica o polegar (simplificação)
    if landmarks[4].x < landmarks[3].x: 
        dedos_estendidos.append(4)
        
    chave = tuple(sorted(dedos_estendidos))
    mensagem = GESTOS_CSV.get(chave, "Gesto não reconhecido")
    return mensagem

@app.route('/')
def index():
    """Renderiza o template HTML."""
    # O Flask procura index.html na pasta 'templates/'
    return render_template('index.html')

# --- SocketIO Events ---

@socketio.on('connect')
def handle_connect():
    print('Cliente conectado ao SocketIO.')

@socketio.on('disconnect')
def handle_disconnect():
    print('Cliente desconectado do SocketIO.')

@socketio.on('video_frame')
def handle_video_frame(data):
    """
    Recebe um frame (como string base64) do JavaScript, processa-o 
    e envia o status de volta.
    """
    # 1. Decodifica o Base64 para binário
    img_data = base64.b64decode(data['frame'].split(',')[1])
    
    # 2. Converte o binário para array numpy e depois para imagem OpenCV
    np_arr = np.frombuffer(img_data, np.uint8)
    img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

    if img is None:
        return

    # 3. Processamento MediaPipe
    img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    result = hands.process(img_rgb)
    
    gesto_detectado = "Nenhum Gesto Detectado"

    if result.multi_hand_landmarks:
        # Se houver detecção, processa a primeira mão
        handLms = result.multi_hand_landmarks[0]
        gesto_detectado = detectar_gesto(handLms.landmark)
        
        # Opcional: Desenhar as landmarks para debug
        # mp_draw = mp.solutions.drawing_utils
        # mp_draw.draw_landmarks(img, handLms, mp_hands.HAND_CONNECTIONS)
        
    # 4. Envia o status de volta para o cliente JS
    socketio.emit('gesto_status', {'status': gesto_detectado})


if __name__ == '__main__':
    print("Certifique-se de que a biblioteca 'eventlet' está instalada: pip install eventlet")
    print("Iniciando o servidor Flask em http://127.0.0.1:5000")
    # Usa socketio.run() em vez de app.run() para rodar o servidor SocketIO
    socketio.run(app, debug=False, host='0.0.0.0', port=5000)