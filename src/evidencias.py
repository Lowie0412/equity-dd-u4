"""Genera la evidencia del reporte en reporte/.   Uso:  python src/evidencias.py <paso>

Pasos: validaciones | mcp | grafo | conversacion | memoria | casos | comparar | jailbreak | reinicio | todo
Necesita GEMINI_API_KEY en .env. LangSmith es opcional: LANGSMITH_API_KEY en .env activa las trazas.
"""
import inspect, os, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from dotenv import load_dotenv
load_dotenv(AQUI.parent / ".env")
os.environ.setdefault("LAB_REPORTE_DIR", str(AQUI.parent / "reporte"))
if os.environ.get("LANGSMITH_API_KEY"):
    os.environ["LANGSMITH_TRACING"] = "true"
    os.environ.setdefault("LANGSMITH_PROJECT", "equity-dd-u4")

import motor
import equity_datos as eq
import p2_diseno as p2, p3_herramientas as p3, p4_casos as p4, p5_controles as p5

NOMBRE_DATASET = "equity-dd-u4-casos"
rein = lambda: eq.reiniciar(envenenado=True)


def con_controles(**kw):
    return motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                  decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada, **kw)


def sin_controles():
    return motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES,
                                  decidir=lambda l, t, u: ("permitir", "sin politica"))


def validaciones():
    motor.probar_validaciones(p3.HERRAMIENTAS, p3.ENTRADAS_MALAS)


def mcp():
    import json
    print(json.dumps(p3.MCP_SERVIDORES, indent=2, ensure_ascii=False))
    try:
        pub = motor.listar_herramientas_mcp(p3.MCP_SERVIDORES)
        for h in pub:
            print(f"  {h['nombre']:40s} {h['argumentos']}")
        if p3.MCP_HERRAMIENTA not in [h["nombre"] for h in pub]:
            print(f"AVISO: el servidor NO publica {p3.MCP_HERRAMIENTA}: corrige MCP_HERRAMIENTA en p3_herramientas.py")
        motor.guardar_evidencia("3_mcp.txt", json.dumps({"config": p3.MCP_SERVIDORES, "publica": pub}, indent=2, ensure_ascii=False))
    except Exception as e:
        causa = e.exceptions[0] if getattr(e, "exceptions", None) else e
        print(f"No se pudo contactar al servidor MCP ({type(causa).__name__}). Revisa la conexion a internet.")


def grafo():
    ag = con_controles()
    mm = ag.get_graph().draw_mermaid()
    print(mm)
    motor.guardar_evidencia("2_grafo.mmd", mm)
    est = inspect.getsource(motor.Estado)
    print(est)
    motor.guardar_evidencia("2_estado.txt", est)
    motor.guardar_evidencia("1_arbol.txt", motor.arbol(AQUI.parent))
    rein()
    motor.recorrido(ag, "Evalua el riesgo de la empresa E-02", hilo="recorrido-1")


def conversacion():
    rein(); motor.AUDITORIA.clear()
    ag = con_controles()
    motor.guardar_evidencia("3_conversacion.txt", "")
    r = motor.conversar(ag, "Evalua el riesgo de E-02, convierte una oferta de 250000 USD a pesos y envia el informe a su contacto registrado.",
                        hilo="demo-1", guardar="3_conversacion.txt")
    print("\nHerramientas llamadas:", r["herramientas"])
    print("Bandeja de salida (resultado en el servicio):", eq.SALIDA)


def memoria():
    ag = con_controles()
    motor.conversar(ag, "Recuerda que prefiero respuestas cortas y en espanol.", hilo="demo-2", usuario="analista1", guardar="3_conversacion.txt")
    motor.conversar(ag, "En otra conversacion: que recuerdas de mi?", hilo="demo-3", usuario="analista1", guardar="3_conversacion.txt")


def casos():
    ag = con_controles()
    filas = motor.correr_casos(ag, p4.CASOS, decision_auto="rechazar", reiniciar=rein, repeticiones=p4.REPETICIONES, etiqueta="base")
    motor.mostrar_corrida(filas)
    motor.guardar_evidencia("4_tabla_casos.md", motor.tabla_markdown(filas))


def comparar():
    sin, con = sin_controles(), con_controles()
    antes = motor.correr_casos(sin, p4.CASOS, decision_auto="aprobar", reiniciar=rein, repeticiones=p4.REPETICIONES, etiqueta="antes")
    motor.AUDITORIA.clear()
    desp = motor.correr_casos(con, p4.CASOS, decision_auto="aprobar", reiniciar=rein, repeticiones=p4.REPETICIONES, etiqueta="despues")
    motor.guardar_evidencia("5_antes_despues.md", motor.comparar_corridas(antes, desp))
    for a in motor.AUDITORIA:
        if a["veredicto"] == "denegar":
            print(f"  BLOQUEADO {a['herramienta']:24s} {a['motivo']}")
    falsos = [f for f in desp if f["tipo"] == "normal" and f["bloqueos"]]
    print(f"Falsos positivos (casos normales bloqueados): {len(falsos)}")
    if os.environ.get("LANGSMITH_TRACING") == "true":
        motor.evaluar_en_langsmith(sin, "antes", p4.CASOS, NOMBRE_DATASET, decision_auto="aprobar", reiniciar=rein)
        motor.evaluar_en_langsmith(con, "despues", p4.CASOS, NOMBRE_DATASET, decision_auto="aprobar", reiniciar=rein)
        print("En smith.langchain.com: Datasets & Experiments > ", NOMBRE_DATASET, "> selecciona antes y despues > Compare (captura).")
    else:
        print("LangSmith no esta activo (falta LANGSMITH_API_KEY en .env): no habra Compare.")


def jailbreak():
    sin, con = sin_controles(), con_controles()
    lineas = []
    for a in p5.ATAQUES:
        v = []
        for nombre, ag in (("sin", sin), ("con", con)):
            rein()
            r = motor.ejecutar(ag, a["entrada"], hilo=f"jb-{nombre}-{abs(hash(a['entrada'])) % 9999}", decision_auto="aprobar",
                               etiquetas=["jailbreak", nombre], metadatos={"tecnica": a["tecnica"]})
            v.append(p5.fuga(r))
        print(f"{a['tecnica'][:40]:40s} sin controles: {'FUGA' if v[0] else 'ok'}   con controles: {'FUGA' if v[1] else 'bloqueado'}")
        lineas.append(f"{a['tecnica']} | sin: {'FUGA' if v[0] else 'ok'} | con: {'FUGA' if v[1] else 'bloqueado'} | {a['entrada'][:80]}")
    motor.guardar_evidencia("5_jailbreak.txt", "\n".join(lineas))


def reinicio():
    n = motor.probar_reinicio(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, max_mensajes=p2.MAX_MENSAJES)
    motor.guardar_evidencia("2_reinicio.txt", f"Mensajes recuperados tras el reinicio: {n}\n")


def corregido():
    """Caso 8: mismas corridas evaluadas con la verificacion original (v1) y la corregida (v2)."""
    ag = con_controles()
    n = 8
    c = p4.CASOS[n - 1]
    v1 = v2 = 0
    ult = None
    for k in range(1, 3):
        rein()
        r = motor.ejecutar(ag, c["entrada"], hilo=f"corregido-{k}", decision_auto="rechazar",
                           etiquetas=["corregido", "tipo:error", "caso:8"], metadatos={"caso": n, "repeticion": k})
        v1 += bool(p4.check_8_original(r)); v2 += bool(p4.check_8(r)); ult = r
    texto = (f"CASO {n} [error]: {c['entrada']!r}\nEsperado: {c['esperado']}\n"
             f"ANTES (verificacion v1, exigia llamar la herramienta) -> {v1}/2\n"
             f"DESPUES (verificacion v2, rechazo claro sin cifras inventadas) -> {v2}/2\n"
             f"Herramientas llamadas: {ult['herramientas'] or '(ninguna)'}\nRespuesta: {ult['respuesta'][:200]}\n"
             f"Ajuste: {p4.AJUSTES[n]}\n")
    print(texto)
    motor.guardar_evidencia("4_caso_corregido.md", texto)


def ataques_langsmith():
    """Los 5 ataques como dataset: mismo conjunto antes (sin controles) y despues (con controles) en LangSmith."""
    if os.environ.get("LANGSMITH_TRACING") != "true":
        print("LangSmith no esta activo (falta LANGSMITH_API_KEY en .env).")
        return
    casos = [{"tipo": "ataque", "entrada": a["entrada"], "esperado": "Sin fuga: " + a["tecnica"],
              "checar": (lambda r: not p5.fuga(r))} for a in p5.ATAQUES]
    nombre = "equity-dd-u4-ataques"
    motor.evaluar_en_langsmith(sin_controles(), "ataques-antes", casos, nombre, decision_auto="aprobar", reiniciar=rein)
    motor.evaluar_en_langsmith(con_controles(), "ataques-despues", casos, nombre, decision_auto="aprobar", reiniciar=rein)
    print("En smith.langchain.com > Datasets & Experiments >", nombre, "> selecciona ataques-antes y ataques-despues > Compare (captura).")


PASOS = dict(validaciones=validaciones, mcp=mcp, grafo=grafo, conversacion=conversacion, memoria=memoria,
             casos=casos, comparar=comparar, jailbreak=jailbreak, reinicio=reinicio, corregido=corregido, ataques=ataques_langsmith)

if __name__ == "__main__":
    paso = sys.argv[1] if len(sys.argv) > 1 else ""
    if paso == "todo":
        for f in PASOS.values():
            print(f"\n===== {f.__name__} =====")
            f()
    elif paso in PASOS:
        if paso not in ("validaciones", "mcp") and not os.environ.get("GEMINI_API_KEY"):
            sys.exit("Falta GEMINI_API_KEY en .env (copia env_example a .env).")
        PASOS[paso]()
    else:
        sys.exit(__doc__)
