import json
import math
import socket
import threading
import tkinter as tk


OBJ3_PORT = 50003


class Object3App:
    def __init__(self, root):
        self.root = root
        self.root.title("Object3 - Графік функції y = f(x)")
        self.root.geometry("680x650+500+20")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.running = True
        self.values = []

        self.info_var = tk.StringVar(value="Очікування даних у буфері обміну...")
        tk.Label(self.root, textvariable=self.info_var, pady=6, padx=10, anchor="w").pack(fill=tk.X)

        self.canvas = tk.Canvas(self.root, bg="white")
        self.canvas.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        self.canvas.bind("<Configure>", lambda e: self.draw_plot())

        self.start_server()

    def start_server(self):
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind(("127.0.0.1", OBJ3_PORT))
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
        if cmd == "PLOT":
            reply_port = int(msg["reply_port"])
            self.read_from_clipboard()
            self.draw_plot()
            self.root.deiconify()
            self.root.lift()
            self.send_reply(reply_port, {"status": "PLOT_DONE"})
        elif cmd == "EXIT":
            self.on_close()

    def read_from_clipboard(self):
        try:
            raw = self.root.clipboard_get()
            self.values = [float(item.replace(",", ".")) for item in raw.split()]
            self.info_var.set(f"Зчитано з буферу обміну точок: {len(self.values)}")
        except (tk.TclError, ValueError):
            self.values = []
            self.info_var.set("Помилка зчитування даних з буферу обміну")

    def draw_plot(self):
        self.canvas.delete("all")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 120 or h < 120:
            return

        pad_left = 65
        pad_right = 30
        pad_top = 30
        pad_bottom = 45

        plot_w = w - pad_left - pad_right
        plot_h = h - pad_top - pad_bottom

        if not self.values:
            self.canvas.create_text(w // 2, h // 2, text="Немає даних для побудови графіка", fill="gray")
            return

        n = len(self.values)
        x_min, x_max = 0, max(1, n - 1)
        y_min = min(self.values)
        y_max = max(self.values)

        if math.isclose(y_min, y_max):
            y_min -= 1.0
            y_max += 1.0
        else:
            margin = (y_max - y_min) * 0.08
            y_min -= margin
            y_max += margin

        def to_px_x(x_val):
            return pad_left + (x_val - x_min) / (x_max - x_min) * plot_w

        def to_px_y(y_val):
            return pad_top + plot_h - (y_val - y_min) / (y_max - y_min) * plot_h

        y_ticks = 6
        for i in range(y_ticks + 1):
            val = y_min + (y_max - y_min) * i / y_ticks
            py = to_px_y(val)
            self.canvas.create_line(pad_left, py, w - pad_right, py, fill="#eaeaea")
            self.canvas.create_line(pad_left - 4, py, pad_left, py, fill="black")
            self.canvas.create_text(pad_left - 8, py, text=f"{val:.2f}", anchor="e", font=("Tahoma", 8))

        x_step = max(1, math.ceil((n - 1) / 10))
        x_indices = list(range(0, n, x_step))
        if (n - 1) not in x_indices:
            x_indices.append(n - 1)

        for idx in x_indices:
            px = to_px_x(idx)
            self.canvas.create_line(px, pad_top, px, pad_top + plot_h, fill="#eaeaea")
            self.canvas.create_line(px, pad_top + plot_h, px, pad_top + plot_h + 4, fill="black")
            self.canvas.create_text(px, pad_top + plot_h + 14, text=str(idx), anchor="n", font=("Tahoma", 8))

        if y_min <= 0 <= y_max:
            zero_y = to_px_y(0.0)
        else:
            zero_y = pad_top + plot_h

        self.canvas.create_line(pad_left, pad_top + plot_h, pad_left, pad_top - 10, arrow=tk.LAST, width=1.5)
        self.canvas.create_line(pad_left, zero_y, w - pad_right + 12, zero_y, arrow=tk.LAST, width=1.5)

        self.canvas.create_text(pad_left - 12, pad_top - 14, text="y", font=("Tahoma", 9, "bold"))
        self.canvas.create_text(w - pad_right + 16, zero_y, text="x", font=("Tahoma", 9, "bold"))

        points = []
        for idx, val in enumerate(self.values):
            points.append((to_px_x(idx), to_px_y(val)))

        if len(points) >= 2:
            flat_coords = [coord for pt in points for coord in pt]
            self.canvas.create_line(*flat_coords, fill="#1f6feb", width=2)

        for px, py in points:
            self.canvas.create_oval(px - 3, py - 3, px + 3, py + 3, fill="#d1242f", outline="#d1242f")

    def on_close(self):
        self.running = False
        try:
            self.server_sock.close()
        except OSError:
            pass
        self.root.destroy()


if __name__ == "__main__":
    main_window = tk.Tk()
    app = Object3App(main_window)
    main_window.mainloop()