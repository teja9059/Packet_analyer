from flask import Flask, render_template, request
from flask_socketio import SocketIO
import threading
import random
import time
from collections import Counter, deque
import numpy as np

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

protocol_counter = Counter()
packet_sizes = deque(maxlen=50)

# 🔥 CONTROL FLAG
running = True

# -----------------------------
# DATA GENERATOR
# -----------------------------
def generate_data():
    global running

    protocols = ["TCP", "UDP", "ICMP"]

    while True:
        if not running:
            time.sleep(1)
            continue

        proto = random.choice(protocols)
        size = random.randint(40, 1500)

        packet = {
            "src": f"192.168.1.{random.randint(1,255)}",
            "dst": f"8.8.8.{random.randint(1,255)}",
            "proto": proto,
            "size": size
        }

        protocol_counter[proto] += 1

        socketio.emit("packet", packet)
        socketio.emit("stats", dict(protocol_counter))

        # ---------------- AI DETECTION ----------------
        packet_sizes.append(size)

        if len(packet_sizes) > 10:
            mean = np.mean(packet_sizes)
            std = np.std(packet_sizes)

            if std > 0:
                z = (size - mean) / std

                if abs(z) > 2.5:
                    socketio.emit("alert", f"⚠️ Size anomaly detected: {size}")

        time.sleep(1)


# -----------------------------
# CONTROL API
# -----------------------------
@app.route("/control", methods=["POST"])
def control():
    global running
    data = request.json

    if data["action"] == "start":
        running = True
    elif data["action"] == "stop":
        running = False

    return {"status": "ok"}


# -----------------------------
# ROUTE
# -----------------------------
@app.route("/")
def index():
    return render_template("index.html")


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    thread = threading.Thread(target=generate_data)
    thread.daemon = True
    thread.start()

    socketio.run(app, debug=True)