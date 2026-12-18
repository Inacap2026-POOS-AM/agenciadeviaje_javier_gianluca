# Guía de preparación para la defensa individual (ES4 · TI3021)

Cada integrante debe poder explicar CUALQUIER parte, no solo la suya.

## 4.1.1 Requerimientos
- ¿Qué problema del cliente resuelve cada RF? (control de destinos → RF-01..04; reservas → RF-11..13; datos sensibles → RNF-01..03).
- ¿Por qué el costo del paquete se calcula y no se digita? (evita inconsistencias; RF-08).
- ¿Qué significa MoSCoW y por qué RF-14 es "Should"?

## 4.1.2 Modelado
- Mostrar la trazabilidad: un RF → caso de uso → clase → método → prueba (sección 3.6).
- ¿Por qué Paquete–Destino es agregación y Usuario–Reserva asociación?
- Explicar los dos BPMN: ¿qué pasa si no hay cupos? ¿si los datos son inválidos?

## 4.1.3 Ágil
- Tu rol, qué historias hiciste, en qué sprint y cuántos puntos.
- ¿Qué entregable tenía cada sprint y qué se movió entre sprints?
- ¿Qué es la Definición de Terminado y cómo la aplicaron?

## 4.1.4 Código y persistencia
- Recorrer `ReservaServicio.reservar` → `ReservaRepo.crear_con_descuento_de_cupos`.
- ¿Qué es una transacción y qué pasaría sin ella? (sobreventa / reserva sin cupos descontados).
- ¿Por qué RESTRICT y no CASCADE en destinos y reservas?
- ¿Por qué se guarda `total` en la reserva? (instantánea de precio).
- Ejemplo de código de IA que modificaron o descartaron y por qué (sección 7).

## 4.1.5 Seguridad
- bcrypt vs SHA-256: sal, costo, resistencia a fuerza bruta.
- ¿Qué es inyección SQL y dónde se previene? (`repositorios.py`, parámetros `?`).
- ¿Por qué el mensaje de login es siempre "Credenciales inválidas"? (enumeración de usuarios).
- ¿Cómo se evita que un cliente cancele la reserva de otro? (control de acceso por objeto).
- Limitaciones reconocidas (sección 6.3) y qué harían en producción.

## Demostración sugerida (3-4 min)
1. Primera ejecución: crear admin → crear 2 destinos → crear paquete.
2. Registrar un cliente → intentar una contraseña débil (rechazada).
3. Reservar → mostrar cupos descontados → cancelar → cupos restituidos.
4. Intentar 5 logins fallidos → cuenta bloqueada.
5. `python -m unittest -v` → pruebas en verde.
