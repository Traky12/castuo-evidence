# UAVcor / SUBER UAV — interoperabilidad de evidencia

**Estado:** contrato localizado; conformidad del productor y recorrido completo pendientes.  
**Coordinación:** [CASTÚO-SYSTEM #855](https://github.com/Traky12/Castuo-system/issues/855).  
**Índice multirrepositorio:** [CASTÚO-SYSTEM PR #856](https://github.com/Traky12/Castuo-system/pull/856).

## Frontera

SUBER UAV en `castuo-agro-edge` genera observaciones y paquetes desde un entorno Edge. Este repositorio define el formato compartido de evidencia; no es una autoridad de identidad, permisos, autorización forestal ni aprobación humana.

El flujo objetivo es:

`castuo-agro-edge` → `EvidenceObject 2.0` → `castuo-e3-001` → eventual recepción controlada por `Castuo-system`.

No se permite que el productor Edge escriba directamente en la base de datos del núcleo ni que el contenido del paquete determine por sí solo el tenant o sus permisos.

## Contrato localizado

- Schema: [schemas/evidence-object-2.0.schema.json](../schemas/evidence-object-2.0.schema.json).
- Base observada: `master`.
- Blob SHA observado: `960c5f2c25aeb6a827163628252a0fa806bee346`.
- Las propiedades de assurance `oneD`, `oneV`, `oneR` y `oneA` son campos del esquema; su mera presencia no constituye evidencia de que esos niveles hayan sido alcanzados.

## Referencias de trabajo

- [CASTÚO-SYSTEM #855 — coordinación UAVcor](https://github.com/Traky12/Castuo-system/issues/855).
- [CASTÚO-SYSTEM PR #856 — índice de integración](https://github.com/Traky12/Castuo-system/pull/856).
- [Edge issue #40 — exportación read-only Edge → Evidence → E3](https://github.com/Traky12/castuo-agro-edge/issues/40).
- [Edge PR #63 — código y ensayos SUBER UAV](https://github.com/Traky12/castuo-agro-edge/pull/63).
- [E3 PR #126 — referencia E3 con CASTÚO-SYSTEM](https://github.com/Traky12/castuo-e3-001/pull/126).

## Condiciones para aceptar interoperabilidad

1. Fijar versión, SHA, semántica y compatibilidad del esquema.
2. Validar la salida real del productor contra el JSON Schema, incluyendo campos obligatorios, valores desconocidos, procedencia y límites de tamaño.
3. Mantener `SIMULATED`, `REAL` e histórico separados. No admitir promoción automática de datos sintéticos a reales.
4. Conservar hash del original, evento, campaña, plan de misión, ejecución, observación y calibración cuando el caso los requiera.
5. Probar paquetes positivos y negativos, alteraciones, firma ausente/inválida, claves desconocidas/revocadas, replay, duplicados y mezcla de ámbito.
6. Mantener revisión humana independiente. Hash y firma no prueban verdad, exactitud de medición, autorización ni aprobación.
7. Regenerar y verificar el manifiesto SHA-256 de cada changeset antes de exportarlo o incorporarlo.

## Estado

- **DOCUMENTED:** el schema 2.0.0 está en `master`.
- **IMPLEMENTED:** el schema existe; esta nota no afirma que el productor UAVcor emita paquetes conformes.
- **TESTED:** falta prueba de compatibilidad productor→schema→E3 sobre SHAs fijados.
- **VALIDATED:** no acreditado.
- **OPERATIONAL:** no acreditado.
- **BLOCKED:** aceptación extremo a extremo y revisión independiente pendientes.
