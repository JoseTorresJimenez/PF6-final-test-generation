import random
import requests

BASE_URL = "https://api-colombia.com/api/v1/TypicalDish"


def get_json(url):
    """Consulta la API y devuelve el JSON convertido a Python, o None si falla."""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError):
        return None


def dish_fetch(num):
    """Recibe un número y devuelve un diccionario con la información del plato.

    Si el plato no existe o hay un error de conexión, devuelve {}.
    """
    dish = get_json(f"{BASE_URL}/{num}")
    if isinstance(dish, dict):
        return dish
    return {}


def fetch_all_dishes():
    """Devuelve la lista de todos los platos (lista vacía si falla)."""
    dishes = get_json(BASE_URL)
    if isinstance(dishes, list):
        return dishes
    return []


def show_dish(dish):
    """Muestra en pantalla la información de un plato."""
    if not dish:
        print("\nNo se pudo obtener el plato. Revisa el número o tu conexión.")
        return

    department = dish.get("department") or {}

    print("\n" + "=" * 50)
    print(f"{dish.get('id')}. {dish.get('name')}")
    print("=" * 50)
    print(f"Departamento: {department.get('name', 'No disponible')}")
    print(f"Descripción:  {dish.get('description') or 'No disponible'}")
    print(f"Ingredientes: {dish.get('ingredients') or 'No disponible'}")
    print(f"Imagen:       {dish.get('imageUrl') or 'No disponible'}")


def show_list(dishes):
    """Muestra el número y el nombre de cada plato de una lista."""
    if not dishes:
        print("\nNo hay platos para mostrar.")
        return

    print()
    for dish in dishes:
        print(f"{dish.get('id'):>3}. {dish.get('name')}")


def search_dishes(text):
    """Devuelve los platos cuyo nombre o ingredientes contienen el texto."""
    text = text.lower()
    results = []
    for dish in fetch_all_dishes():
        name = (dish.get("name") or "").lower()
        ingredients = (dish.get("ingredients") or "").lower()
        if text in name or text in ingredients:
            results.append(dish)
    return results


def recommend_dish():
    """Devuelve un plato al azar (la recomendación del chef)."""
    dishes = fetch_all_dishes()
    if dishes:
        return random.choice(dishes)
    return {}


def main():
    print("¡Bienvenido al restaurante de sabores colombianos!")

    while True:
        print("\n--- MENÚ ---")
        print("1. Ver todos los platos")
        print("2. Consultar un plato por número")
        print("3. Buscar por nombre o ingrediente")
        print("4. Recomendación del chef")
        print("5. Salir")

        option = input("Elige una opción: ").strip()

        if option == "1":
            show_list(fetch_all_dishes())
        elif option == "2":
            number = input("Número del plato: ").strip()
            if number.isdecimal():
                show_dish(dish_fetch(int(number)))
            else:
                print("Debes escribir un número entero positivo.")
        elif option == "3":
            text = input("Nombre o ingrediente: ").strip()
            if text:
                show_list(search_dishes(text))
            else:
                print("Debes escribir algo para buscar.")
        elif option == "4":
            print("\nHoy el chef recomienda...")
            show_dish(recommend_dish())
        elif option == "5":
            print("¡Buen provecho! Hasta pronto.")
            break
        else:
            print("Opción no válida. Elige un número del 1 al 5.")


if __name__ == "__main__":
    main()