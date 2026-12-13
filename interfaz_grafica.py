"""Interfaz gráfica para el menú de platos típicos de Colombia."""

import io
import queue
import random
import threading
import tkinter as tk
from tkinter import ttk

import requests

from main import dish_fetch, fetch_all_dishes

try:
    from PIL import Image, ImageTk
except ImportError:  # Sin Pillow la aplicación funciona, pero sin fotos
    Image = ImageTk = None


def download_image(url):
    """Descarga la foto de un plato y la reduce. Devuelve None si no se puede."""
    if Image is None or not url:
        return None
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        image = Image.open(io.BytesIO(response.content))
        image.thumbnail((420, 260))
        return image.convert("RGB")
    except (requests.RequestException, OSError):
        return None


class DishApp:
    def __init__(self, root):
        self.root = root
        self.dishes = []     # todos los platos
        self.visible = []    # los que aparecen en la lista
        self.photo = None    # referencia para que Tkinter no borre la foto
        self.request_id = 0  # permite ignorar respuestas atrasadas
        self.results = queue.Queue()

        root.title("Sabores de Colombia")
        root.geometry("840x700")
        root.minsize(700, 550)

        self.build_widgets()
        self.check_results()
        self.load_list()

    def build_widgets(self):
        ttk.Label(
            self.root, text="Sabores de Colombia", font=("Helvetica", 20, "bold")
        ).pack(pady=10)

        # Se coloca antes que el cuerpo para que siempre quede visible
        self.status = ttk.Label(self.root, padding=(10, 4))
        self.status.pack(side="bottom", fill="x")

        body = ttk.Frame(self.root, padding=10)
        body.pack(fill="both", expand=True)

        # Panel izquierdo: búsqueda y lista
        left = ttk.Frame(body)
        left.pack(side="left", fill="y")

        ttk.Label(left, text="Buscar por nombre o ingrediente:").pack(anchor="w")
        self.search_text = tk.StringVar()
        self.search_text.trace_add("write", lambda *_: self.filter_list())
        ttk.Entry(left, textvariable=self.search_text, width=34).pack(fill="x", pady=4)

        list_frame = ttk.Frame(left)
        list_frame.pack(fill="both", expand=True)
        self.listbox = tk.Listbox(list_frame, width=32, exportselection=False)
        scroll = ttk.Scrollbar(list_frame, command=self.listbox.yview)
        self.listbox.config(yscrollcommand=scroll.set)
        self.listbox.pack(side="left", fill="both", expand=True)
        scroll.pack(side="left", fill="y")
        self.listbox.bind("<<ListboxSelect>>", self.on_select)

        ttk.Button(
            left, text="Recomendación del chef", command=self.recommend
        ).pack(fill="x", pady=(8, 0))
        ttk.Button(left, text="Recargar lista", command=self.load_list).pack(
            fill="x", pady=(4, 0)
        )

        # Panel derecho: foto e información
        right = ttk.Frame(body, padding=(15, 0, 0, 0))
        right.pack(side="left", fill="both", expand=True)

        self.image_label = ttk.Label(right, anchor="center")
        self.image_label.pack(fill="x")

        self.info = tk.Text(
            right, wrap="word", font=("Helvetica", 12), state="disabled",
            width=40, height=10, padx=10, pady=10,
        )
        self.info.tag_config("title", font=("Helvetica", 16, "bold"))
        self.info.tag_config("bold", font=("Helvetica", 12, "bold"))
        info_scroll = ttk.Scrollbar(right, command=self.info.yview)
        self.info.config(yscrollcommand=info_scroll.set)
        info_scroll.pack(side="right", fill="y", pady=(8, 0))
        self.info.pack(side="left", fill="both", expand=True, pady=(8, 0))


    # --- Consultas en segundo plano (la ventana no se congela) ---

    def run_in_background(self, work, on_done):
        def task():
            self.results.put((on_done, work()))

        threading.Thread(target=task, daemon=True).start()

    def check_results(self):
        while not self.results.empty():
            on_done, result = self.results.get()
            on_done(result)
        self.root.after(100, self.check_results)

    # --- Lista ---

    def load_list(self):
        self.status.config(text="Cargando platos...")
        self.run_in_background(fetch_all_dishes, self.list_loaded)

    def list_loaded(self, dishes):
        self.dishes = dishes
        self.filter_list()
        if not dishes:
            self.status.config(
                text="No se pudo cargar la lista. Revisa tu conexión y pulsa Recargar."
            )

    def filter_list(self):
        text = self.search_text.get().strip().lower()
        self.visible = [
            dish for dish in self.dishes
            if text in (dish.get("name") or "").lower()
            or text in (dish.get("ingredients") or "").lower()
        ]
        self.listbox.delete(0, "end")
        for dish in self.visible:
            self.listbox.insert("end", f"{dish.get('id')}. {dish.get('name')}")
        self.status.config(text=f"{len(self.visible)} platos")

    # --- Detalle ---

    def on_select(self, _event):
        selection = self.listbox.curselection()
        if selection:
            self.load_dish(self.visible[selection[0]].get("id"))

    def recommend(self):
        if self.visible:
            index = random.randrange(len(self.visible))
            self.listbox.selection_clear(0, "end")
            self.listbox.selection_set(index)
            self.listbox.see(index)
            self.load_dish(self.visible[index].get("id"))

    def load_dish(self, num):
        self.request_id += 1
        current = self.request_id
        self.status.config(text="Cargando plato...")

        def work():
            dish = dish_fetch(num)
            return current, dish, download_image(dish.get("imageUrl"))

        self.run_in_background(work, self.dish_loaded)

    def dish_loaded(self, result):
        current, dish, image = result
        if current != self.request_id:
            return  # el usuario ya eligió otro plato

        self.photo = ImageTk.PhotoImage(image) if image else None
        self.image_label.config(image=self.photo or "")

        self.info.config(state="normal")
        self.info.delete("1.0", "end")
        if dish:
            department = (dish.get("department") or {}).get("name", "No disponible")
            self.info.insert("end", f"{dish.get('name')}\n\n", "title")
            for label, value in (
                ("Departamento", department),
                ("Descripción", dish.get("description")),
                ("Ingredientes", dish.get("ingredients")),
            ):
                self.info.insert("end", f"{label}: ", "bold")
                self.info.insert("end", f"{value or 'No disponible'}\n\n")
            self.status.config(text="Listo")
        else:
            self.info.insert("end", "No se pudo obtener el plato.")
            self.status.config(text="Error de conexión")
        self.info.config(state="disabled")


def main():
    root = tk.Tk()
    DishApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
