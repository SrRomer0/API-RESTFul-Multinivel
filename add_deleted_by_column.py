import psycopg2
import os
from dotenv import load_dotenv

def main():
    load_dotenv()
    
    DB_USER = os.getenv('DB_USER')
    DB_PASSWORD = os.getenv('DB_PASSWORD')
    DB_HOST = os.getenv('DB_HOST')
    DB_PORT = os.getenv('DB_PORT')
    DB_NAME = os.getenv('DB_NAME')
    
    DB_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    
    try:
        conn = psycopg2.connect(DB_URL)
        cur = conn.cursor()
        
        # Verificar si la columna existe
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'categories' AND column_name = 'deleted_by'
        """)
        exists = cur.fetchone()
        
        if not exists:
            # Agregar la columna
            cur.execute('ALTER TABLE categories ADD COLUMN deleted_by VARCHAR')
            conn.commit()
            print('✅ Columna deleted_by agregada correctamente')
        else:
            print('✅ Columna deleted_by ya existe')
            
        # Verificar todas las columnas
        cur.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'categories' 
            ORDER BY ordinal_position
        """)
        columns = [row[0] for row in cur.fetchall()]
        print(f'📋 Columnas actuales: {", ".join(columns)}')
        
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f'❌ Error: {e}')

if __name__ == "__main__":
    main()
