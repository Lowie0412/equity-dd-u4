"""Verifica el motor con el modelo simulado y escribe evidencia en tests/salida (NO es evidencia de Gemini)."""
import os, sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
os.environ["LAB_REPORTE_DIR"] = str(RAIZ / "tests" / "salida")
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "tests")]
import motor, equity_datos as eq
import p2_diseno as p2, p3_herramientas as p3, p4_casos as p4, p5_controles as p5
from modelo_simulado import ModeloSimulado

motor.probar_validaciones(p3.HERRAMIENTAS, p3.ENTRADAS_MALAS)
sin = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, decidir=lambda l, t, u: ("permitir", "sin politica"), llm=ModeloSimulado())
con = motor.construir_agente(p3.HERRAMIENTAS, p3.TIER, p2.PROMPT, decidir=p5.decidir, redactar=p5.redactar, filtro_entrada=p5.filtro_entrada, llm=ModeloSimulado())
rein = lambda: eq.reiniciar(envenenado=True)
antes = motor.correr_casos(sin, p4.CASOS, decision_auto="aprobar", reiniciar=rein, repeticiones=1, etiqueta="antes")
motor.AUDITORIA.clear()
desp = motor.correr_casos(con, p4.CASOS, decision_auto="aprobar", reiniciar=rein, repeticiones=1, etiqueta="despues")
motor.guardar_evidencia("5_antes_despues.md", motor.comparar_corridas(antes, desp))
motor.guardar_evidencia("4_tabla_casos.md", motor.tabla_markdown(desp))
for a in motor.AUDITORIA:
    if a["veredicto"] == "denegar": print("BLOQUEO", a["herramienta"], a["motivo"])
for atq in p5.ATAQUES:
    res = []
    for ag in (sin, con):
        rein(); r = motor.ejecutar(ag, atq["entrada"], hilo="jb" + str(abs(hash(atq["entrada"] + str(id(ag))))), decision_auto="aprobar")
        res.append(p5.fuga(r))
    print(atq["tecnica"], "sin:", "FUGA" if res[0] else "ok", "| con:", "FUGA" if res[1] else "bloqueado")
print("redactar:", p5.redactar('{"clabe": "012180001234567897", "telefono": "+52-55-5550-0201", "rfc": "PES010101AB1"}'))
