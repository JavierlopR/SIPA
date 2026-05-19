## 🚀 Pasos para subir a GitHub

### 1. Crear el repositorio en GitHub
Ve a [github.com/new](https://github.com/new) y crea un repositorio llamado `sipa`.
- Visibilidad: **Public** (para que el badge de Colab funcione)
- **No** marques "Initialize with README" (ya lo tenemos)

### 2. Conectar y subir
```bash
# En PowerShell o Terminal, desde C:\Users\javie\CascadeProjects\sipa
git remote add origin https://github.com/TU_USUARIO/sipa.git
git branch -M main
git push -u origin main
```

### 3. Actualizar el badge de Colab en README.md
Reemplaza `TU_USUARIO` con tu usuario real de GitHub en la línea:
```
[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/TU_USUARIO/sipa/blob/main/SIPA_Portfolio_Tracker.ipynb)
```
