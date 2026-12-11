
import socket
import json
import threading
import time
import random

# --- НАЛАШТУВАННЯ ---

WIDTH, HEIGHT = 800, 600

BALL_SPEED = 5
PADDLE_SPEED = 10
COUNTDOWN_START = 3

PORT = 8081


class GameServer:

    def __init__(self, host="localhost", port=PORT):

        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server.bind((host, port))
        self.server.listen(2)

        print("Сервер запущено!")

        self.clients = {0: None, 1: None}
        self.connected = {0: False, 1: False}

        self.lock = threading.Lock()
        self.restart_requests = set()

        self.reset_game_state()

    # --- ПОЧАТКОВИЙ СТАН ГРИ ---

    def reset_game_state(self):

        self.paddles = {0: 250, 1: 250}
        self.scores = [0, 0]

        self.ball = {
            "x": WIDTH // 2,
            "y": HEIGHT // 2,
            "vx": BALL_SPEED * random.choice([-1, 1]),
            "vy": BALL_SPEED * random.choice([-1, 1])
        }

        self.countdown = COUNTDOWN_START
        self.game_over = False
        self.winner = None

        self.sound_event = None
        self.sound_id = 0

    # --- ЗАПАМ'ЯТОВУЄМО ЗВУКОВУ ПОДІЮ ---

    def set_sound_event(self, event):

        self.sound_event = event
        self.sound_id += 1

    # --- ОТРИМАННЯ КОМАНД ВІД ГРАВЦІВ ---

    def handle_client(self, pid):

        conn = self.clients[pid]
        buffer = ""

        try:
            while True:

                data = conn.recv(64).decode()

                if not data:
                    break

                buffer += data

                while "\n" in buffer:

                    command, buffer = buffer.split("\n", 1)

                    with self.lock:

                        if command == "UP" and not self.game_over:
                            self.paddles[pid] = max(
                                60,
                                self.paddles[pid] - PADDLE_SPEED
                            )

                        elif command == "DOWN" and not self.game_over:
                            self.paddles[pid] = min(
                                HEIGHT - 100,
                                self.paddles[pid] + PADDLE_SPEED
                            )

                        elif command == "RESTART" and self.game_over:

                            self.restart_requests.add(pid)
                            print(f"Гравець {pid} готовий до рестарту")

        except:
            pass

        with self.lock:

            self.connected[pid] = False
            self.game_over = True
            self.winner = 1 - pid

            print(f"Гравець {pid} відключився")

    # --- НАДСИЛАННЯ СТАНУ ГРИ ---

    def broadcast_state(self):

        state = json.dumps({
            "paddles": self.paddles,
            "ball": self.ball,
            "scores": self.scores,
            "countdown": max(self.countdown, 0),
            "winner": self.winner if self.game_over else None,
            "sound_event": self.sound_event,
            "sound_id": self.sound_id
        }) + "\n"

        for pid, conn in self.clients.items():

            if conn and self.connected[pid]:

                try:
                    conn.sendall(state.encode())

                except:
                    self.connected[pid] = False
                    self.game_over = True
                    self.winner = 1 - pid

    # --- ЛОГІКА РУХУ М'ЯЧА ---

    def ball_logic(self):

        # Зворотний відлік
        while self.countdown > 0 and not self.game_over:

            time.sleep(1)

            with self.lock:
                self.countdown -= 1
                self.broadcast_state()

        # Основний цикл гри
        while not self.game_over:

            with self.lock:

                # Рух м'яча
                self.ball["x"] += self.ball["vx"]
                self.ball["y"] += self.ball["vy"]

                # Відбивання від верхньої та нижньої стін
                if self.ball["y"] <= 20 or self.ball["y"] >= HEIGHT - 20:

                    self.ball["vy"] *= -1
                    self.set_sound_event("wall_hit")

                # Відбивання від платформ
                if (
                    self.ball["x"] <= 40
                    and self.ball["vx"] < 0
                    and self.paddles[0] <= self.ball["y"] <= self.paddles[0] + 100
                ) or (
                    self.ball["x"] >= WIDTH - 40
                    and self.ball["vx"] > 0
                    and self.paddles[1] <= self.ball["y"] <= self.paddles[1] + 100
                ):

                    self.ball["vx"] *= -1
                    self.set_sound_event("platform_hit")

                # М'яч вилетів ліворуч
                if self.ball["x"] < 0:

                    self.scores[1] += 1
                    self.set_sound_event("score")
                    self.reset_ball()

                # М'яч вилетів праворуч
                elif self.ball["x"] > WIDTH:

                    self.scores[0] += 1
                    self.set_sound_event("score")
                    self.reset_ball()

                # Перевірка переможця
                if self.scores[0] >= 10:

                    self.game_over = True
                    self.winner = 0

                elif self.scores[1] >= 10:

                    self.game_over = True
                    self.winner = 1

                self.broadcast_state()

            time.sleep(0.016)

    # --- ПОВЕРНЕННЯ М'ЯЧА В ЦЕНТР ---

    def reset_ball(self):

        self.ball = {
            "x": WIDTH // 2,
            "y": HEIGHT // 2,
            "vx": BALL_SPEED * random.choice([-1, 1]),
            "vy": BALL_SPEED * random.choice([-1, 1])
        }

    # --- ПІДКЛЮЧЕННЯ ГРАВЦІВ ---

    def accept_players(self):

        for pid in [0, 1]:

            print(f"Очікуємо гравця {pid}...")

            conn, address = self.server.accept()

            self.clients[pid] = conn
            self.connected[pid] = True

            conn.sendall((str(pid) + "\n").encode())

            print(f"Гравець {pid} підключився: {address}")

            threading.Thread(
                target=self.handle_client,
                args=(pid,),
                daemon=True
            ).start()

    # --- ЗАПУСК СЕРВЕРА ---

    def run(self):

        self.accept_players()

        while all(self.connected.values()):

            with self.lock:
                self.restart_requests.clear()
                self.reset_game_state()

            print("Гра починається!")

            self.ball_logic()

            if not all(self.connected.values()):
                break

            print(f"Переміг гравець {self.winner}!")

            # Очікуємо, поки обидва гравці натиснуть K
            while (
                len(self.restart_requests) < 2
                and all(self.connected.values())
            ):

                time.sleep(0.1)

            if not all(self.connected.values()):
                break

            print("Перезапускаємо гру!")

        # Закриваємо підключення
        for conn in self.clients.values():

            if conn:
                try:
                    conn.close()
                except:
                    pass

        self.server.close()


# --- ЗАПУСК ---

GameServer().run()
