import { HttpClient } from '@angular/common/http';
import { Injectable, computed, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';

// Lo que va DENTRO del token (lo pone la API en crear_token)
export interface Usuario {
  rol: 'cliente' | 'tatuador';
  nombre: string;
  telefono: string | null; // solo los clientes
  exp: number;             // cuándo caduca (segundos desde 1970)
}

// Guarda quién ha iniciado sesión.
// El "token" es como una pulsera de un festival: la API nos la da al entrar
// y la enseñamos en cada petición para demostrar quiénes somos.
@Injectable({ providedIn: 'root' })
export class AuthService {
  private http = inject(HttpClient);
  private readonly api = 'http://127.0.0.1:8000';

  // localStorage: el token sobrevive aunque recargues la página
  readonly token = signal<string | null>(localStorage.getItem('token'));

  // Todo esto se recalcula solo cuando cambia el token
  readonly usuario = computed(() => leerToken(this.token()));
  readonly conectado = computed(() => this.usuario() !== null);
  readonly esTatuador = computed(() => this.usuario()?.rol === 'tatuador');
  readonly esCliente = computed(() => this.usuario()?.rol === 'cliente');

  // CLIENTE, paso 1: POST /login/codigo → la API le manda 6 cifras por WhatsApp
  async pedirCodigo(telefono: string) {
    await firstValueFrom(this.http.post(`${this.api}/login/codigo`, { telefono }));
  }

  // CLIENTE, paso 2: POST /login/verificar → {"token": "..."}
  // o {"falta_nombre": true} si es su primera vez y aún no sabemos cómo se llama
  async verificarCodigo(telefono: string, codigo: string, nombre: string | null) {
    const respuesta = await firstValueFrom(
      this.http.post<{ token?: string; falta_nombre?: boolean }>(`${this.api}/login/verificar`, {
        telefono,
        codigo,
        nombre,
      }),
    );
    if (respuesta.token) {
      this.guardar(respuesta.token);
      return 'dentro';
    }
    return 'falta_nombre';
  }

  // TATUADOR: POST /login con correo y contraseña → {"token": "..."}
  async entrarTatuador(email: string, contrasena: string) {
    const respuesta = await firstValueFrom(
      this.http.post<{ token: string }>(`${this.api}/login`, { email, contrasena }),
    );
    this.guardar(respuesta.token);
  }

  salir() {
    localStorage.removeItem('token');
    this.token.set(null);
  }

  // A dónde va cada uno al entrar
  paginaDeInicio() {
    return this.esTatuador() ? '/panel' : '/mis-citas';
  }

  // Adónde ir tras entrar: la página que pedía (?volver=...) o su página de inicio.
  // Solo rutas internas ("/algo"), nunca una web externa.
  destinoTrasEntrar(volver: string | null) {
    const valida = volver?.startsWith('/') && !volver.startsWith('//');
    return valida ? volver! : this.paginaDeInicio();
  }

  private guardar(token: string) {
    localStorage.setItem('token', token);
    this.token.set(token);
  }
}

// Un JWT son 3 trozos separados por puntos: cabecera.DATOS.firma
// Los datos solo están en base64 (NO cifrados): se pueden leer, pero no cambiar sin romper la firma.
// Por eso Angular los usa para decidir qué ENSEÑAR, y la API para decidir qué PERMITIR.
function leerToken(token: string | null): Usuario | null {
  if (!token) return null;
  try {
    const base64 = token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/');
    const bytes = Uint8Array.from(atob(base64), (letra) => letra.charCodeAt(0));
    const usuario: Usuario = JSON.parse(new TextDecoder().decode(bytes)); // TextDecoder: para tildes y ñ
    return usuario.exp * 1000 > Date.now() ? usuario : null; // caducado → como si no hubiera
  } catch {
    return null; // token roto
  }
}
