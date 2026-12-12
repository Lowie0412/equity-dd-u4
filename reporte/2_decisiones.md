| Decision | Opcion elegida | Alternativa | Razon |
|---|---|---|---|
| Framework | LangGraph | LangChain create_agent | Necesito pausa humana y control de las aristas. |
| Memoria de corto plazo | Checkpointer con thread_id | Reenviar todo el historial a mano | Se guarda solo y permite reanudar tras una aprobacion pendiente. |
| Memoria de largo plazo | Store por usuario | Un archivo JSON suelto | Se consulta por namespace y es parte del mismo ciclo. |
| Modelo | Gemini (nivel gratuito) | Un modelo de pago | Costo cero para el curso; los datos son sinteticos. |
| Estado del grafo | Solo la lista de mensajes | Guardar fichas y cifras en el estado | Estado minimo: las fichas viven en la fuente de datos, no en el estado. |
| Calculos de riesgo | En codigo (herramienta propia) | Pedirle las cuentas al modelo | El modelo no debe hacer aritmetica financiera: se verifica con pruebas. |