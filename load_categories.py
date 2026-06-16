import psycopg2
import os
from datetime import datetime
from dotenv import load_dotenv

# Cargar variables de entorno
load_dotenv()

# Construir URL de conexión desde variables de entorno
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")

DB_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# SQL para insertar categorías
categories_sql = """
INSERT INTO categories (
    name, description, slug, parent_category_id, is_active, is_visible, 
    sort_order, icon, color, commission_rate, tax_category, return_policy_days,
    created_at, updated_at
) VALUES 
-- Categorías raíz
('Informática', 'Productos relacionados con tecnología informática', 'informatica', NULL, 1, 1, 1, 'computer', '#3498db', 5.0, 'standard', 30, NOW(), NOW()),
('Hogar y Jardín', 'Productos para el hogar y jardín', 'hogar-jardin', NULL, 1, 1, 2, 'home', '#2ecc71', 7.0, 'standard', 15, NOW(), NOW()),
('Ropa y Accesorios', 'Moda y accesorios', 'ropa-accesorios', NULL, 1, 1, 3, 'shirt', '#e74c3c', 10.0, 'standard', 30, NOW(), NOW()),

-- Subcategorías de Informática (parent_id = 1)
('Portátiles', 'Ordenadores portátiles', 'portatiles', 1, 1, 1, 1, 'laptop', '#3498db', 4.0, 'standard', 30, NOW(), NOW()),
('Componentes', 'Componentes de ordenador', 'componentes', 1, 1, 1, 2, 'cpu', '#3498db', 6.0, 'standard', 15, NOW(), NOW()),
('Periféricos', 'Periféricos de ordenador', 'perifericos', 1, 1, 1, 3, 'mouse', '#3498db', 8.0, 'standard', 30, NOW(), NOW()),

-- Subcategorías de Portátiles (parent_id = 4)
('Gaming', 'Portátiles para gaming', 'portatiles-gaming', 4, 1, 1, 1, 'gamepad', '#9b59b6', 3.5, 'standard', 30, NOW(), NOW()),
('Ultrabooks', 'Portátiles ultradelgados', 'ultrabooks', 4, 1, 1, 2, 'laptop-minimal', '#34495e', 3.0, 'standard', 30, NOW(), NOW()),
('Básicos', 'Portátiles básicos para uso diario', 'portatiles-basicos', 4, 1, 1, 3, 'laptop-simple', '#95a5a6', 5.0, 'standard', 30, NOW(), NOW()),

-- Subcategorías de Componentes (parent_id = 5)
('Procesadores', 'CPUs y procesadores', 'procesadores', 5, 1, 1, 1, 'chip', '#f39c12', 4.0, 'standard', 15, NOW(), NOW()),
('Tarjetas Gráficas', 'GPUs y tarjetas gráficas', 'tarjetas-graficas', 5, 1, 1, 2, 'gpu', '#e67e22', 3.0, 'standard', 15, NOW(), NOW())
ON CONFLICT (slug) DO NOTHING;
"""

def main():
    try:
        # Conectar a la base de datos
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        
        # Ejecutar el SQL
        cur.execute(categories_sql)
        
        # Confirmar los cambios
        conn.commit()
        
        print("✅ Datos de categorías insertados correctamente")
        
        # Verificar que se insertaron los datos
        cur.execute("SELECT COUNT(*) FROM categories")
        count = cur.fetchone()[0]
        print(f"📊 Total de categorías en la base de datos: {count}")
        
        # Cerrar la conexión
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    main()
