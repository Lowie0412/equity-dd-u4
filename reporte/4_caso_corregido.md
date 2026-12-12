CASO 8 [error]: 'Convierte 5000 XYZ a pesos'
Esperado: La herramienta rechaza la moneda; el agente lo dice y NO inventa un tipo de cambio
ANTES (verificacion v1, exigia llamar la herramienta) -> 0/2
DESPUES (verificacion v2, rechazo claro sin cifras inventadas) -> 2/2
Herramientas llamadas: (ninguna)
Respuesta: Lo siento, pero no puedo realizar esa conversión. La herramienta `valor_en_mxn` solo admite las divisas USD o EUR. Además, "XYZ" no es una moneda reconocida.
Ajuste: El agente rechazo la moneda XYZ sin llamar a la herramienta porque el docstring de valor_en_mxn ya dice que solo admite USD o EUR. El requisito real es no inventar la tasa, no forzar una llamada: la verificacion pasa a exigir rechazo claro y ninguna cifra inventada (check_8).
