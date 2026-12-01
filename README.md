
<img width="1258" height="645" alt="winpack" src="https://github.com/user-attachments/assets/ce256184-4662-43e2-84e3-bb47ec639181" />

# Rsv WinPack

Instala todas tus aplicaciones de Windows en un solo lugar. Marcas las que quieres, pulsas **Instalar Seleccionados** y Rsv WinPack se encarga del resto usando [winget](https://learn.microsoft.com/windows/package-manager/), el gestor de paquetes oficial de Microsoft.

Pensado para después de reinstalar Windows: navegadores, herramientas de desarrollo, utilidades, multimedia, gaming, drivers y runtimes, todo en una sola ventana.

## Características

- Instalación **silenciosa** con `winget` (sin clics en cada instalador).
- Pide **permisos de administrador** automáticamente al abrir.
- Lista agrupada por categorías, con barra de progreso y estado por aplicación.
- Instala **una app a la vez** (Windows Installer no soporta varias en paralelo).
- **Catálogo editable** en `catalogo.json`: agregar una app es agregar una línea.
- Botón **Agregar App Manualmente** (ID de winget o enlace de descarga).
- Soporte para apps que no están en winget mediante **enlaces** oficiales.
- Posibilidad de **actualizar el catálogo desde internet** sin recompilar (ver más abajo).

> **Próximamente:** iconos por app y perfiles rápidos (Gamer, Streamer, Desarrollador).

## Requisitos

- Windows 10 u 11 con **winget** (viene con "App Installer" de la Microsoft Store).
- Python 3.10 o superior (solo si lo ejecutas desde el código fuente).

## Usar el .exe (recomendado)

1. Descarga `RsvWinPack.exe` y `catalogo.json` desde la sección **Releases** del repositorio.
2. Déjalos en la **misma carpeta**.
3. Abre `RsvWinPack.exe` y acepta el aviso de administrador.
4. Marca las apps y pulsa **Instalar Seleccionados**.

> Windows SmartScreen o tu antivirus pueden advertir sobre un programa nuevo sin firma digital. Es habitual en ejecutables creados con PyInstaller. Si prefieres no confiar en el `.exe`, puedes ejecutar el código fuente o compilarlo tú mismo.

## Ejecutar desde el código fuente

```powershell
git clone https://github.com/TU_USUARIO/Rsv-WinPack.git
cd Rsv-WinPack
python -m pip install -r requirements.txt
python rsv_winpack.py
```

## Compilar tu propio .exe

Con Python instalado, haz doble clic en `build_exe.bat`, o ejecuta:

```powershell
python -m pip install -r requirements-build.txt
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin --name RsvWinPack --collect-all customtkinter --add-data "catalogo.json;." rsv_winpack.py
```

El resultado queda en `dist\RsvWinPack.exe`. El logo (`rsv_logo.png`) y el icono (`rsv.ico`) se incluyen dentro del `.exe` automáticamente; para cambiarlos, reemplaza esos dos archivos antes de compilar.

## Catálogo de aplicaciones

Las apps se definen en `catalogo.json`:

```json
[
  {"nombre": "Google Chrome", "id": "Google.Chrome", "cat": "Navegadores"},
  {"nombre": "Muelle Dock", "tipo": "link", "url": "https://github.com/...", "cat": "Utilidades"}
]
```

| Campo    | Descripción                                                                 |
|----------|-----------------------------------------------------------------------------|
| `nombre` | Nombre que se muestra en la lista.                                          |
| `id`     | ID exacto del paquete en winget (búscalo con `winget search <nombre>`).     |
| `cat`    | Categoría. Si no existe, se crea una sección nueva.                         |
| `tipo`   | Opcional. `"link"` abre una URL en el navegador en lugar de usar winget.   |
| `url`    | Enlace oficial de descarga (solo para `tipo: "link"`).                      |
| `args`   | Opcional. Lista de argumentos extra para winget, por ejemplo `["--scope", "machine"]`. |

Para comprobar que todos los IDs existen:

```powershell
(Get-Content catalogo.json -Raw | ConvertFrom-Json) | Where-Object { $_.id } | ForEach-Object {
  winget show --id $_.id -e *> $null
  if ($LASTEXITCODE -ne 0) { "NO ENCONTRADO: $($_.id)" }
}
```

### Archivos de catálogo que lee la app

1. `catalogo.json`: el catálogo principal del proyecto.
2. Catálogo remoto (opcional): si defines `CATALOGO_URL` en `rsv_winpack.py` con la URL *raw* de un `catalogo.json` en GitHub, la app lo descarga al abrir y añade las apps nuevas sin recompilar.
3. `catalogo_usuario.json`: apps agregadas con el botón **Agregar App Manualmente** (archivo personal, no se sube al repositorio).

Si el mismo `id` aparece en varios, gana el último.

## Problemas frecuentes

- **"No se encontró winget"**: instala *App Installer* desde la Microsoft Store y vuelve a abrir.
- **La ventana no abre**: revisa `error.log`, que se crea junto al programa cuando algo falla.
- **Una app da error**: puede que su ID haya cambiado. Búscala con `winget search` y corrige el `id` en `catalogo.json`.
- **Docker Desktop, drivers y algunos runtimes** pueden pedir reiniciar el equipo.

## Licencia

MIT. Consulta el archivo `LICENSE`.
