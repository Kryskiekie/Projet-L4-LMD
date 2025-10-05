import cv2
import numpy as np
import serial
import threading
from ultralytics import YOLO
import time

# === Initialisation du port série ===
arduino = serial.Serial('COM15', 9600)  # Remplace COM15 par ton port Arduino
time.sleep(2)  # Laisse le temps à Arduino de démarrer

# === Chargement du modèle YOLOv8 ===
try:        
    model = YOLO("best2.pt")
except Exception as e:
    print(f'[ERREUR] Échec de chargement du modèle: {e}')
    exit() 

classe_cible = ['vehicule', 'voiture']
counts = [0, 0]

def detect_camera(camera_id, index):
    print(f'[INFO] Démarrage de la webcam {camera_id}...')
    cap = cv2.VideoCapture(camera_id)
    cap.set(3, 320)  # Résolution plus faible pour rapidité
    cap.set(4, 240)
    
    if not cap.isOpened():
        print(f"[ERREUR] Caméra {camera_id} inaccessible")
        exit()

    while True:
        ret, frame = cap.read()
        if not ret:
            continue

        results = model.predict(source=frame, stream=True, verbose=False, conf=0.4)
        count = 0
        for result in results:
            classes = result.boxes.cls.cpu().numpy().astype(int)
            for class_id in classes:
                name = model.names[class_id]
                if name in classe_cible:
                    count += 1
        counts[index] = count

        cv2.putText(frame, f"Détectés : {count}", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
        cv2.imshow(f"Caméra {index+1}", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyWindow(f"Caméra {index+1}")

def controle_servos_et_timing():
    while True:
        gauche = counts[0]
        droite = counts[1]

        print(f"[INFO] Voie Gauche : {gauche} | Voie Droite : {droite}")

        # Logique de calcul du temps
        if gauche > droite:
            temps_gauche = 10
            temps_droite = 5
            arduino.write(b'g\n')  # Optionnel : tourner vers gauche
        elif droite > gauche:
            temps_gauche = 5
            temps_droite = 10
            arduino.write(b'd\n')  # Optionnel : tourner vers droite
        else:
            temps_gauche = temps_droite = 7
            arduino.write(b's\n')  # Optionnel : centrer

        # Envoi du timing à Arduino (sous forme : 10,5\n)
        message = f"{temps_gauche},{temps_droite}\n"
        print(f"[ENVOI] Temps d'arrêt → Gauche: {temps_gauche}s | Droite: {temps_droite}s")
        #arduino.write(message.encode())

        time.sleep(3)  # Nouvelle comparaison toutes les 10 secondes

# === Lancement des threads ===
t1 = threading.Thread(target=detect_camera, args=(0, 0))  # Caméra gauche
t2 = threading.Thread(target=detect_camera, args=(1, 1))  # Caméra droite
t3 = threading.Thread(target=controle_servos_et_timing)

t1.start()
t2.start()
t3.start()

t1.join()
t2.join()
t3.join()
