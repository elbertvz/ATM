#!/bin/bash

# chmod +x activate.sh
# ./activate.sh
# source activate.sh

ENV_NAME=".vatm"

if [ -f "$ENV_NAME/bin/activate" ]; then
    echo "Activando entorno $ENV_NAME..."
    source "$ENV_NAME/bin/activate"
else
    echo "Error: No se encontró la carpeta '$ENV_NAME'."
    read -p "Presione Enter para continuar..."
fi
