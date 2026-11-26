import os
import sys
import json
import time
import socket
import threading
import subprocess
import tkinter as tk
from tkinter import messagebox


LAB6_PORT = 50001
OBJ2_PORT = 50002
OBJ3_PORT = 50003


class ParamDialog(tk.Toplevel):
    def __init__(self, parent, defaults):
        super().__init__(parent)
        self.title("Параметри завдання")
        self.resizable(False, False)
        self.result = None

        self.transient(parent)
        self.grab_set()

        frame = tk.Frame(self, padx=15, pady=12)
        frame.pack(fill=tk.BOTH, expand=True)

        tk.Label(frame, text="Кількість елементів (n):").grid(row=0, column=0, sticky="w", pady=4)
        self.entry_n = tk.Entry(frame, width=18)
        self.entry_n.insert(0, str(defaults[0]))
        self.entry_n.grid(row=0, column=1, pady=4, padx=(10, 0))

        tk.Label(frame, text="Мінімальне значення (Min):").grid(row=1, column=0, sticky="w", pady=4)
        self.entry_min = tk.Entry(frame, width=18)
        self.entry_min.insert(0, str(defaults[1]))
        self.entry_min.grid(row=1, column=1, pady=4, padx=(10, 0))

        tk.Label(frame, text="Максимальне значення (Max):").grid(row=2, column=0, sticky="w", pady=4)
        self.entry_max = tk.Entry(frame, width=18)
        self.entry_max.insert(0, str(defaults[2]))
        self.entry_max.grid(row=2, column=1, pady=4, padx=(10, 0))

        btn_frame = tk.Frame(frame)
        btn_frame.grid(row=3, column=0, columnspan=2, pady=(12, 0))

        tk.Button(btn_frame, text="Виконати", width=11, command=self.on_ok).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Скасувати", width=11, command=self.destroy).pack(side=tk.LEFT, padx=5)

        self.bind("<Return>", lambda e: self.on_ok())
        self.bind("<Escape>", lambda e: self.destroy())

        self.update_idletasks()
        px = parent.winfo_rootx() + 40
        py = parent.winfo_rooty() + 40
        self.geometry(f"+{px}+{py}")
        self.entry_n.focus_set()

    def on_ok(self):
        try:
            n = int(self.entry_n.get().strip())
            min_val = float(self.entry_min.get().strip().replace(",", "."))
            max_val = float(self.entry_max.get().strip().replace(",", "."))
            if n < 2:
                messagebox.showerror("Помилка", "Параметр n має бути цілим числом не менше 2.", parent=self)
                return
            if min_val >= max_val:
                messagebox.showerror("Помилка", "Параметр Min має бути меншим за Max.", parent=self)
                return
            self.result = (n, min_val, max_val)
            self.destroy()
        except ValueError:
            messagebox.showerror("Помилка", "Введіть коректні числові значення.", parent=self)


class Lab6Manager:
    def __init__(self, root):
        self.root = root
        self.root.title("Lab6 - Менеджер системи")
        self.root.geometry("380x240+20+20")
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        self.last_params = (25, -10.0, 10.0)
        self.processes = []
        self.running = True
        self.base_dir = os.path.dirname(os.path.abspath(__file__))

        self.setup_menu()
        self.setup_ui()
        self.start_server()

    def setup_menu(self):
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        work_menu = tk.Menu(menubar, tearoff=0)
        work_menu.add_command(label="Ввести параметри та виконати", command=self.open_dialog)
        work_menu.add_separator()
        work_menu.add_command(label="Вихід", command=self.on_close)
        menubar.add_cascade(label="Робота", menu=work_menu)

    def setup_ui(self):
        container = tk.Frame(self.root, padx=15, pady=15)
        container.pack(fill=tk.BOTH, expand=True)

        tk.Label(
            container,
            text="Лабораторна робота №6",
            font=("Tahoma", 10, "bold")
        ).pack(anchor="w")

        self.status_var = tk.StringVar(value="Стан: очікування команди користувача")
        tk.Label(
            container,
            textvariable=self.status_var,
            wraplength=340,
            justify="left",
            pady=10
        ).pack(anchor="w")

        tk.Button(
            container,
            text="Запустити обчислення",
            command=self.open_dialog,
            padx=12,
            pady=5
        ).pack(anchor="w", pady=(5, 0))

    def start_server(self):
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind(("127.0.0.1", LAB6_PORT))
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

    def is_port_open(self, port):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(0.2)
            return s.connect_ex(("127.0.0.1", port)) == 0

    def ensure_program(self, script_name, port):
        if self.is_port_open(port):
            return True
        script_path = os.path.join(self.base_dir, script_name)
        proc = subprocess.Popen([sys.executable, script_path])
        self.processes.append(proc)
        for _ in range(60):
            if self.is_port_open(port):
                return True
            time.sleep(0.05)
        return False

    def send_message(self, port, payload):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(1.0)
                s.connect(("127.0.0.1", port))
                s.sendall(json.dumps(payload).encode("utf-8"))
                return True
        except OSError:
            return False

    def open_dialog(self):
        dialog = ParamDialog(self.root, self.last_params)
        self.root.wait_window(dialog)
        if dialog.result:
            self.last_params = dialog.result
            n, min_val, max_val = dialog.result
            self.execute_workflow(n, min_val, max_val)

    def execute_workflow(self, n, min_val, max_val):
        self.status_var.set("Стан: підключення до Object2...")
        if not self.ensure_program("Object2.py", OBJ2_PORT):
            messagebox.showerror("Помилка", "Не вдалося запустити Object2.py")
            return

        self.status_var.set("Стан: передача параметрів у Object2...")
        self.send_message(OBJ2_PORT, {
            "cmd": "GENERATE",
            "n": n,
            "min": min_val,
            "max": max_val,
            "reply_port": LAB6_PORT
        })

    def handle_message(self, msg):
        status = msg.get("status")
        if status == "DATA_READY":
            self.status_var.set("Стан: дані в буфері обміну. Запуск Object3...")
            if not self.ensure_program("Object3.py", OBJ3_PORT):
                messagebox.showerror("Помилка", "Не вдалося запустити Object3.py")
                return
            self.send_message(OBJ3_PORT, {
                "cmd": "PLOT",
                "reply_port": LAB6_PORT
            })
        elif status == "PLOT_DONE":
            n, min_val, max_val = self.last_params
            self.status_var.set(
                f"Стан: виконано успішно (n={n}, Min={min_val}, Max={max_val}).\n"
                "Можна задати нові параметри."
            )
            self.root.lift()

    def on_close(self):
        self.running = False
        self.send_message(OBJ2_PORT, {"cmd": "EXIT"})
        self.send_message(OBJ3_PORT, {"cmd": "EXIT"})
        for proc in self.processes:
            if proc.poll() is None:
                proc.terminate()
        try:
            self.server_sock.close()
        except OSError:
            pass
        self.root.destroy()


if __name__ == "__main__":
    main_window = tk.Tk()
    app = Lab6Manager(main_window)
    main_window.mainloop()