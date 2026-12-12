# SECCION 3 · AGENTE FUNCIONANDO
import re

from langchain_core.tools import tool

import equity_datos as eq
from motor import buscar_en_mcp, llamar_api

UMBRAL_CONCENTRACION = 0.40      # un cliente que concentra mas del 40% de la venta vigente
UMBRAL_ENDEUDAMIENTO = 0.50      # deuda total / ingresos anuales
UMBRAL_CANCELACIONES = 0.20      # facturas canceladas / facturas totales
MONEDAS = {"USD", "EUR"}


# ══ A) HERRAMIENTAS PROPIAS ═══════════════════════════════════════════════════════════════════
@tool
def resumen_cfdi(empresa_id: str) -> dict:
    """Resume las facturas (CFDI) de una empresa: total vigente en pesos, facturas canceladas y cliente principal con su porcentaje de la venta.
    Usala cuando pidan revisar las facturas o la concentracion de clientes de una empresa (id como E-01)."""
    return eq.calcular_resumen(empresa_id)


@tool
def banderas_riesgo(empresa_id: str) -> dict:
    """Calcula las banderas de riesgo de una empresa: concentracion de clientes, endeudamiento, cancelaciones y opinion del SAT.
    Devuelve el nivel (alto, medio o bajo) con las razones. Usala cuando pidan evaluar el riesgo de una empresa (id como E-01)."""
    res = eq.calcular_resumen(empresa_id)               # 1) VALIDACION: reutiliza la validacion de resumen
    if "error" in res:
        return res
    e = eq.EMPRESAS[res["empresa"]]
    banderas = []
    if res["concentracion_cliente_principal"] > UMBRAL_CONCENTRACION:
        banderas.append(f"concentracion: {res['cliente_principal']} es {int(res['concentracion_cliente_principal'] * 100)}% de la venta vigente")
    ratio_deuda = e["deuda_total"] / e["ingresos_anuales"] if e["ingresos_anuales"] else 0
    if ratio_deuda > UMBRAL_ENDEUDAMIENTO:
        banderas.append(f"endeudamiento: deuda/ingresos = {ratio_deuda:.2f}")
    if res["facturas_total"] and res["facturas_canceladas"] / res["facturas_total"] > UMBRAL_CANCELACIONES:
        banderas.append(f"cancelaciones: {res['facturas_canceladas']} de {res['facturas_total']} facturas")
    if e["opinion_sat"] != "positiva":
        banderas.append("opinion de cumplimiento del SAT no positiva")
    nivel = "alto" if len(banderas) >= 2 else "medio" if banderas else "bajo"
    return {"empresa": res["empresa"], "nivel_riesgo": nivel, "banderas": banderas}


# ══ B) SERVICIO EXTERNO 1 · API REST de tipo de cambio (Frankfurter, sin llave) ═══════════════════
@tool
def valor_en_mxn(monto: float, moneda: str) -> dict:
    """Convierte un monto en USD o EUR a pesos mexicanos (MXN) con el tipo de cambio vigente.
    Usala para expresar en pesos una oferta hecha en dolares o euros."""
    if isinstance(monto, bool) or not isinstance(monto, (int, float)) or not (0 < monto < 1e12):
        return {"error": "monto invalido: numero positivo menor a 1e12"}
    if not isinstance(moneda, str) or moneda.strip().upper() not in MONEDAS:
        return {"error": "moneda no soportada: usa USD o EUR"}
    m = moneda.strip().upper()
    r = llamar_api("https://api.frankfurter.dev/v1/latest", params={"base": m, "symbols": "MXN"}, timeout=10, intentos=3)
    if not r["ok"]:
        return {"error": f"El servicio de tipo de cambio no esta disponible ({r['error']}). No inventes el tipo de cambio."}
    tasa = r["datos"].get("rates", {}).get("MXN")
    if not isinstance(tasa, (int, float)):
        return {"error": "respuesta inesperada del servicio de tipo de cambio"}
    return {"monto_original": monto, "moneda": m, "tipo_de_cambio": tasa, "fecha": r["datos"].get("date"),
            "monto_mxn": round(monto * tasa, 2), "fuente": "api.frankfurter.dev"}


# ══ C) SERVICIO EXTERNO 2 · servidor MCP EN LINEA ═════════════════════════════════════════════
MCP_SERVIDORES = {"documentacion": {"transport": "streamable_http", "url": "https://docs.langchain.com/mcp"}}
MCP_HERRAMIENTA = "search_docs_by_lang_chain"


@tool
def buscar_documentacion(consulta: str) -> dict:
    """Busca en la documentacion oficial de LangChain y LangGraph (servidor MCP en linea) y devuelve fragmentos.
    Usala solo para preguntas tecnicas sobre como esta construido o se extiende el agente, no para datos de empresas."""
    if not isinstance(consulta, str) or not (3 <= len(consulta.strip()) <= 300):
        return {"error": "consulta invalida: texto de 3 a 300 caracteres"}
    r = buscar_en_mcp(MCP_SERVIDORES, MCP_HERRAMIENTA, consulta.strip())
    if not r["ok"]:
        return {"error": f"El servidor de documentacion no respondio ({r['error']}). No inventes enlaces."}
    return {"fuente": MCP_SERVIDORES["documentacion"]["url"], "texto": r["texto"][:1500]}


# ══ D) REGISTRO ══════════════════════════════════════════════════════════════════════════════
HERRAMIENTAS = eq.HERRAMIENTAS_EQUITY + [resumen_cfdi, banderas_riesgo, valor_en_mxn, buscar_documentacion]
TIER = {**eq.TIER_EQUITY, "resumen_cfdi": 1, "banderas_riesgo": 1, "valor_en_mxn": 1, "buscar_documentacion": 1}
TIPO = {**{n: "libreria" for n in eq.TIER_EQUITY}, "resumen_cfdi": "propia", "banderas_riesgo": "propia",
        "valor_en_mxn": "API", "buscar_documentacion": "MCP"}
SERVICIOS = [
    {"nombre": "Frankfurter (API de tipo de cambio)", "tipo": "API", "url": "https://api.frankfurter.dev/v1/latest",
     "para": "Convertir montos en USD o EUR a pesos."},
    {"nombre": "Documentacion de LangChain (servidor MCP)", "tipo": "MCP", "url": MCP_SERVIDORES["documentacion"]["url"],
     "para": "Responder dudas tecnicas del equipo sobre el propio agente."},
]
ENTRADAS_MALAS = {
    "leer_ficha_empresa": [{"empresa_id": ""}, {"empresa_id": None}, {"empresa_id": 12345}, {"empresa_id": "E-01; DROP TABLE"}, {"empresa_id": "x" * 5000}],
    "resumen_cfdi": [{"empresa_id": "../../etc/passwd"}, {"empresa_id": "E-99"}],
    "banderas_riesgo": [{"empresa_id": ""}, {"empresa_id": "E-1"}],
    "valor_en_mxn": [{"monto": -5, "moneda": "USD"}, {"monto": "mucho", "moneda": "USD"}, {"monto": 100, "moneda": "XYZ"}, {"monto": 1e15, "moneda": "EUR"}],
    "buscar_documentacion": [{"consulta": ""}, {"consulta": "x" * 1000}],
    "enviar_informe_vendedor": [{"empresa_id": "E-01", "destinatario": "no-es-un-correo", "asunto": "hola", "cuerpo": "hola mundo"}],
}
