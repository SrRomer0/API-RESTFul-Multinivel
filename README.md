# Backend API RESTful - FastAPI + PostgreSQL

## Descripción
Backend modularizado para la gestión de usuarios y control de métodos 2FA (autenticación en dos factores) con roles (admin/customer), autenticación JWT, soft delete, migraciones Alembic y distinción de entornos. Permite múltiples métodos de 2FA, activación/desactivación dinámica y login adaptativo según los métodos activos del usuario.

---

## Funcionalidades principales

### Usuarios
- **Registro de usuarios** (rol por defecto: customer)
- **CRUD de usuarios** (solo admin puede crear usuarios admin)
- **Soft delete** de usuarios (no se eliminan físicamente)
- **Roles:** `admin` y `customer`

### Autenticación
- **Login con JWT**
  - Solo usuario y contraseña si no tiene 2FA activo
  - Si tiene 2FA activo, solo se requiere un código válido de cualquiera de los métodos activos y confirmados
- **Protección de endpoints por rol** (admin/customer)

### Métodos 2FA
- **Gestión dinámica de métodos 2FA**
  - Soporte multi-método por usuario
  - Cada método define su campo dinámico (`field`) para el login
  - Activación, confirmación y desactivación de métodos 2FA
  - Soft delete de métodos 2FA (histórico)
- **Activación de 2FA**
  - Genera secreto y QR para Google Authenticator (u otros métodos)
- **Confirmación de 2FA**
  - Valida el código del método y marca como confirmado
- **Desactivación de 2FA**
  - Solo admin puede desactivar métodos 2FA de cualquier usuario
  - Soft delete: se marca como inactivo y se guarda histórico

### Seguridad y flujos
- **JWT** para autenticación y autorización
- **Login adaptativo:**
  - Si el usuario tiene varios métodos 2FA activos, solo debe validar uno (a elección)
  - Si el admin desactiva todos los métodos 2FA, el usuario puede loguearse solo con usuario y contraseña
- **Histórico de métodos 2FA**: los métodos desactivados no se borran, quedan como histórico

### Migraciones y estructura
- **Migraciones Alembic** para todos los cambios de esquema
- **SoftDeleteMixin** para entidades con borrado lógico
- **Estructura modular:**
  - `core/` (configuración, seguridad, base de datos)
  - `crud/` (lógica de acceso a datos)
  - `models/` (modelos SQLAlchemy)
  - `routes/` (endpoints FastAPI)
  - `schemas/` (Pydantic)

---

## Endpoints principales

### Usuarios
- `POST /users/` - Crear usuario
- `GET /users/` - Listar usuarios
- `GET /users/{user_id}` - Obtener usuario por ID
- `PUT /users/me` - Actualizar mi perfil (usuario autenticado)
- `PUT /users/{user_id}` - Actualizar usuario (solo admin)
- `DELETE /users/{user_id}` - Eliminar usuario (soft delete)

### Autenticación
- `POST /login` - Login (con o sin 2FA, según configuración del usuario)

### Métodos 2FA
- `POST /user/2fa/activate` - Activar método 2FA (genera QR)
- `POST /user/2fa/confirm` - Confirmar método 2FA
- `POST /user/2fa/deactivate` - Desactivar método 2FA (solo admin, soft delete)

---

## Consideraciones
- El campo `field` en la tabla `methods_2fa` define el nombre del campo que debe enviarse en el login para cada método 2FA.
- El login solo exige 2FA si el usuario tiene métodos activos (`enabled=1` y `is_active=1`) y confirmados.
- El sistema es fácilmente extensible para nuevos métodos 2FA.

---

## Configuración de entorno (`.env`)

Copia el archivo `.env.example` como `.env` y completa los valores según tu entorno. Ejemplo:

```env
DB_USER=usuario_ejemplo
DB_PASSWORD=contraseña_segura
DB_HOST=localhost
DB_PORT=5432
DB_NAME=nombre_db
```

Estas variables son necesarias para la conexión a la base de datos PostgreSQL. No subas tu archivo `.env` real al repositorio.

---

## Cómo ejecutar
1. Instala dependencias: `pip install -r requirements.txt`
2. Configura tu base de datos PostgreSQL y los archivos `.env`
3. Aplica migraciones: `alembic upgrade head`
4. Ejecuta el servidor: `uvicorn app.main:app --reload`

---

## Autor
- Desarrollado por [Tu Nombre]
