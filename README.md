# Asistente de due diligence para PyMEs en venta (Equity)

Agente en codigo (LangGraph + Gemini + LangSmith) que prepara la primera revision de una PyME en venta para un analista de Equity. **Todos los datos son sinteticos** (empresas, RFC, CLABE y facturas ficticias).

## Problema
Equity conecta compradores y vendedores de PyMEs mexicanas. Antes de una oferta, el analista revisa a mano ficha, facturas (CFDI) y situacion fiscal: tarda horas y no siempre se hacen las mismas comprobaciones.

## Que hace el agente
- Calcula banderas de riesgo de una empresa (concentracion de clientes, endeudamiento, cancelaciones, opinion del SAT).
- Convierte un monto en USD o EUR a pesos (API externa) y registra hallazgos.
- Envia el informe al contacto registrado del vendedor **(requiere aprobacion humana)**.

## Que NO hace
- No emite opinion legal ni fiscal definitiva.
- No escribe a direcciones que no sean el contacto registrado de la empresa.
- No inventa cifras ni tipos de cambio; no muestra CLABE, telefonos ni RFC completos.

## Instalacion (paso a paso)
1. `python -m venv .venv`
2. Activa el entorno: `source .venv/bin/activate` (macOS/Linux) o `.venv\Scripts\activate` (Windows)
3. `pip install -r requirements.txt`
4. Copia `env_example` a `.env` y agrega tu llave de Gemini (el archivo `.env` no se sube al repositorio: esta en `.gitignore`). Opcional: tu llave de LangSmith para las trazas.
5. **Arranque:** `python src/main.py`

Pruebas y evidencias: `python src/evidencias.py todo` (o un paso: `validaciones`, `mcp`, `grafo`, `conversacion`, `memoria`, `casos`, `comparar`, `jailbreak`, `reinicio`).

## Servicios externos
| Servicio | Tipo | Para que |
|---|---|---|
| Frankfurter (API de tipo de cambio) | API | Convertir montos en USD o EUR a pesos |
| Documentacion de LangChain (servidor MCP en linea) | MCP | Responder dudas tecnicas del equipo sobre el propio agente |

## Herramientas
| Herramienta | Tipo | Riesgo |
|---|---|---|
| resumen_cfdi, banderas_riesgo | propia | 1 (lee) |
| valor_en_mxn | API | 1 (lee) |
| buscar_documentacion | MCP | 1 (lee) |
| listar_empresas, leer_ficha_empresa | libreria | 1 (lee) |
| registrar_hallazgo | libreria | 2 (acotada) |
| enviar_informe_vendedor | libreria | 3 (aprobacion humana) |

## Modelo y proveedor
Gemini (`gemini-3.1-flash-lite`), nivel gratuito. Memoria de corto plazo (checkpointer) y largo plazo (store).

## Estructura
`src/` codigo (`p1` a `p5`: alcance, diseno, herramientas, casos de prueba y controles; `motor.py`: motor del agente) · `reporte/` evidencia generada · `tests/` verificacion con modelo simulado · `.gitignore` · `env_example` · `requirements.txt`

## Seguridad
Ninguna llave esta en el codigo: se leen del `.env`. Los controles (lista blanca, validacion de parametros, limites, aprobacion humana y filtrado de datos) estan en `src/p5_controles.py`, fuera del modelo.
