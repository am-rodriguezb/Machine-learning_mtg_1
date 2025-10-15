# Setup local • Kedro + Jupyter (Windows)

Fecha: 2025-09-25

## 1) Crear y activar entorno (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m ipykernel install --user --name mtg_kedro_env --display-name "Python (mtg_kedro)"
```

## 2) Colocar los datos
- Copia `all_mtg_cards.csv` a `data/01_raw/all_mtg_cards.csv`
- Descomprime tus mazos (CSV) en `data/01_raw/decks/`

## 3) Abrir notebooks
- `notebooks/00_entorno_kedro.ipynb` → prueba carga desde `conf/base/catalog.yml`
- `notebooks/01_exploracion_preprocesamiento.ipynb` → CRISP-DM (fases 1–3)

## 4) Ejecutar Jupyter
```powershell
jupyter notebook
```
Selecciona el kernel **Python (mtg_kedro)**.
