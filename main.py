"""
API de inventario de perfumes - Proyecto Sistemas Operativos (UTP)
Estudiante: 1089934549
"""
from uuid import UUID

import jwt
import psycopg2
import psycopg2.extras
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import PyJWKClient
from pydantic import BaseModel

# ---------- Configuracion ----------
KEYCLOAK = "http://10.180.23.147:8080/realms/realm-1089934549"
CLIENTE = "api-perfumes"

# Los 3 nodos del cluster: si el primero no responde, prueba con el siguiente
BD = (
    "host=10.180.23.15,10.180.23.142,10.180.23.185 port=26257 "
    "dbname=perfumes_1089934549 user=root sslmode=disable connect_timeout=3"
)

app = FastAPI(title="API Perfumes 1089934549")
seguridad = HTTPBearer(auto_error=False)
# Llaves publicas de Keycloak para revisar la firma del token
llaves = PyJWKClient(KEYCLOAK + "/protocol/openid-connect/certs")
psycopg2.extras.register_uuid()


class Perfume(BaseModel):
    nombre: str
    marca: str
    precio: float
    cantidad: int = 0


# ---------- Revisar el token (el carne) ----------
def validar_token(cred: HTTPAuthorizationCredentials = Depends(seguridad)):
    if cred is None:
        raise HTTPException(status_code=401, detail="Falta el token")
    try:
        llave = llaves.get_signing_key_from_jwt(cred.credentials)
        datos = jwt.decode(
            cred.credentials,
            llave.key,
            algorithms=["RS256"],
            issuer=KEYCLOAK,
            options={"verify_aud": False},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token vencido")
    except Exception:
        raise HTTPException(status_code=401, detail="Token no valido")
    if datos.get("azp") != CLIENTE:
        raise HTTPException(status_code=401, detail="El token es de otro cliente")
    return datos


# ---------- Hablar con CockroachDB ----------
def consultar(sql, parametros=()):
    con = psycopg2.connect(BD)
    try:
        with con:
            with con.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, parametros)
                return cur.fetchall() if cur.description else []
    finally:
        con.close()


# ---------- Rutas de la API ----------
@app.get("/")
def inicio():
    return {"mensaje": "API de perfumes funcionando"}


@app.get("/yo")
def quien_soy(token=Depends(validar_token)):
    return {"usuario": token.get("preferred_username"), "emisor": token["iss"], "vence": token["exp"]}


@app.get("/perfumes")
def listar(token=Depends(validar_token)):
    return consultar("SELECT * FROM perfumes ORDER BY nombre")


@app.get("/perfumes/{id}")
def consultar_uno(id: UUID, token=Depends(validar_token)):
    filas = consultar("SELECT * FROM perfumes WHERE id = %s", (id,))
    if not filas:
        raise HTTPException(status_code=404, detail="Ese perfume no existe")
    return filas[0]


@app.post("/perfumes", status_code=201)
def crear(p: Perfume, token=Depends(validar_token)):
    return consultar(
        "INSERT INTO perfumes (nombre, marca, precio, cantidad) VALUES (%s, %s, %s, %s) RETURNING *",
        (p.nombre, p.marca, p.precio, p.cantidad),
    )[0]


@app.put("/perfumes/{id}")
def actualizar(id: UUID, p: Perfume, token=Depends(validar_token)):
    filas = consultar(
        "UPDATE perfumes SET nombre=%s, marca=%s, precio=%s, cantidad=%s WHERE id=%s RETURNING *",
        (p.nombre, p.marca, p.precio, p.cantidad, id),
    )
    if not filas:
        raise HTTPException(status_code=404, detail="Ese perfume no existe")
    return filas[0]


@app.delete("/perfumes/{id}")
def eliminar(id: UUID, token=Depends(validar_token)):
    filas = consultar("DELETE FROM perfumes WHERE id=%s RETURNING id", (id,))
    if not filas:
        raise HTTPException(status_code=404, detail="Ese perfume no existe")
    return {"eliminado": str(id)}
