import json
import random
import socket
import threading
import tkinter as tk


OBJ2_PORT = 50002


class Object2App:
    def __init__(self, root):
        self.root = root
        self.root.title("Object2 - Генератор вектора (double)")
        self.root.geometry("460x360+20+310")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.running = True

        self.info_var = tk.StringVar(value="Очікування повідомлення від Lab6...")
        tk.Label(self.root, textvariable=self.info_var, pady=6, padx=10, anchor="w").pack(fill=tk.X)

        text_frame = tk.Frame(self.root, padx=10, pady=5)
        text_frame.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(text_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.text_area = tk.Text(
            text_frame,
            font=("Consolas", 10),
            yscrollcommand=scrollbar.set,
            state=tk.DISABLED
        )
        self.text_area.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.text_area.yview)

        self.start_server()

    def start_server(self):
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind(("127.0.0.1", OBJ2_PORT))
        self.server_sock.listen(5)

        t = threading.Thread(target=self.listen_loop, daemon=True)
        t.start()

    def listen_loop(self):
        while self.running:
            try:
                conn, _ = self.server_sock.accept()
                data = conn.recv(4096).decode("utf-8")
                conn.close()
                if data:
                    msg = json.loads(data)
                    self.root.after(0, self.handle_message, msg)
            except OSError:
                break

    def send_reply(self, port, payload):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(1.0)
                s.connect(("127.0.0.1", port))
                s.sendall(json.dumps(payload).encode("utf-8"))
        except OSError:
            pass

    def handle_message(self, msg):
        cmd = msg.get("cmd")
        if cmd == "GENERATE":
            n = int(msg["n"])
            min_val = float(msg["min"])
            max_val = float(msg["max"])
            reply_port = int(msg["reply_port"])

            vector = [random.uniform(min_val, max_val) for _ in range(n)]
            self.display_vector(vector, n, min_val, max_val)
            self.copy_to_clipboard(vector)

            self.root.deiconify()
            self.root.lift()
            self.send_reply(reply_port, {"status": "DATA_READY"})
        elif cmd == "EXIT":
            self.on_close()

    def display_vector(self, vector, n, min_val, max_val):
        self.info_var.set(f"Згенеровано вектор: n = {n}, діапазон [{min_val}; {max_val}]")
        cols = 5
        lines = []
        for i in range(0, len(vector), cols):
            chunk = vector[i:i + cols]
            row_str = "".join(f"{val:11.4f}" for val in chunk)
            lines.append(row_str)

        self.text_area.config(state=tk.NORMAL)
        self.text_area.delete("1.0", tk.END)
        self.text_area.insert("1.0", "\n".join(lines))
        self.text_area.config(state=tk.DISABLED)

    def copy_to_clipboard(self, vector):
        clipboard_text = "\n".join(f"{val:.6f}" for val in vector)
        self.root.clipboard_clear()
        self.root.clipboard_append(clipboard_text)
        self.root.update()

    def on_close(self):
        self.running = False
        try:
            self.server_sock.close()
        except OSError:
            pass
        self.root.destroy()


if __name__ == "__main__":
    main_window = tk.Tk()
    app = Object2App(main_window)
    main_window.mainloop()