from app.core.security import get_password_hash

if __name__ == "__main__":
    password = input("Introduce la contraseña a hashear: ")
    print(get_password_hash(password))
