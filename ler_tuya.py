import csv
import os
import sys
from datetime import datetime, timezone, timedelta
from dotenv import load_dotenv
import tinytuya

load_dotenv()

FUSO_BR = timezone(timedelta(hours=-3))
ARQUIVO_CSV = "temperaturas_3_sensores.csv"

SENSORES = [
    ("ir_watch", os.environ["DEVICE_ID_IR_WATCH"]),
    ("sensor_th", os.environ["DEVICE_ID_SENSOR_TH"]),
    ("smart_ir_th", os.environ["DEVICE_ID_SMART_IR_TH"]),
]

cloud = tinytuya.Cloud(
    apiRegion=os.environ["TUYA_REGION"],
    apiKey=os.environ["TUYA_ACCESS_ID"],
    apiSecret=os.environ["TUYA_ACCESS_SECRET"],
)


def extrair_th(device_id):
    resposta = cloud.getstatus(device_id)
    if not resposta or not resposta.get("success", True):
        print(f"Aviso: falha ao consultar {device_id}: {resposta}", file=sys.stderr)
        return "", ""

    dps = {item["code"]: item["value"] for item in resposta.get("result", [])}

    temp_bruta = dps.get("va_temperature")
    if temp_bruta is None:
        temp_bruta = dps.get("temp_current")

    umid_bruta = dps.get("va_humidity")
    if umid_bruta is None:
        umid_bruta = dps.get("humidity_value")

    temp = round(temp_bruta / 10, 1) if isinstance(temp_bruta, (int, float)) else ""
    umid = (
        round(umid_bruta / 10, 1)
        if isinstance(umid_bruta, (int, float)) and umid_bruta > 100
        else (umid_bruta if umid_bruta is not None else "")
    )
    return temp, umid


def main():
    agora = datetime.now(FUSO_BR).strftime("%Y-%m-%d %H:%M:%S")
    linha = [agora]
    cabecalho = ["timestamp"]
    valores_coletados = []

    for apelido, dev_id in SENSORES:
        cabecalho.extend([f"{apelido}_temp_c", f"{apelido}_umid_pct"])
        temp, umid = extrair_th(dev_id)
        linha.extend([temp, umid])
        valores_coletados.extend([temp, umid])

    if all(v == "" for v in valores_coletados):
        print("Erro: nenhum sensor retornou dados validos.", file=sys.stderr)
        sys.exit(1)

    arquivo_existe = os.path.isfile(ARQUIVO_CSV)
    with open(ARQUIVO_CSV, mode="a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if not arquivo_existe:
            writer.writerow(cabecalho)
        writer.writerow(linha)


if __name__ == "__main__":
    main()
