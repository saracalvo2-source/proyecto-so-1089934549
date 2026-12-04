# Proyecto Sistemas Operativos - 1089934549

Solución empresarial sobre Incus para CloudSoft Labs: autenticación con Keycloak, una API con FastAPI y una base de datos distribuida con CockroachDB (3 nodos). Recurso de la API: inventario de perfumes.

## Contenedores

| Contenedor | IP | Memoria | CPU | Servicio |
|---|---|---|---|---|
| keycloak-server-1089934549 | 10.180.23.147 | 1 GiB | 2 | Keycloak 26 con Java 21 (puerto 8080) |
| api-server-1089934549 | 10.180.23.210 | 512 MiB | 1 | API FastAPI (puerto 8000) |
| db-node1-1089934549 | 10.180.23.15 | 768 MiB | 1 | CockroachDB (puerto 26257) |
| db-node2-1089934549 | 10.180.23.142 | 768 MiB | 1 | CockroachDB (puerto 26257) |
| db-node3-1089934549 | 10.180.23.185 | 768 MiB | 1 | CockroachDB (puerto 26257) |

## Archivos

- `main.py`: código de la API (crear, consultar, actualizar y eliminar perfumes, protegida con el token de Keycloak).
- `api.service`: servicio systemd de la API (va en api-server, en /etc/systemd/system/).
- `keycloak.service`: servicio systemd de Keycloak, con el límite de memoria de Java (-Xmx512m).
- `cockroach.service`: servicio systemd de CockroachDB. Es el del nodo 3. En cada nodo solo cambia `--advertise-addr` por la IP de ese nodo.
- `token.sh`: pide un token a Keycloak con el usuario de prueba.

## Cómo iniciar cada servicio

Todos los servicios arrancan solos con systemd cuando arranca su contenedor. Para hacerlo a mano:

```bash
incus start db-node1-1089934549 db-node2-1089934549 db-node3-1089934549 keycloak-server-1089934549 api-server-1089934549
incus exec db-node1-1089934549 -- systemctl start cockroach
incus exec db-node2-1089934549 -- systemctl start cockroach
incus exec db-node3-1089934549 -- systemctl start cockroach
incus exec keycloak-server-1089934549 -- systemctl start keycloak
incus exec api-server-1089934549 -- systemctl start api
```

Ver el estado del clúster:

```bash
incus exec db-node1-1089934549 -- cockroach node status --insecure --host=10.180.23.15:26257
```

## Cómo probar

1. Sacar un token: `bash token.sh`
2. Abrir Swagger: http://10.180.23.210:8000/docs
3. Botón Authorize, pegar el token y probar las rutas de /perfumes.
4. Sin token la API responde 401.
