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

export interface DatosRegistro {
  nombre: string;
  telefono: string;
  email: string;
  contrasena: string;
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

  // POST /login → {"token": "..."}
  async entrar(email: string, contrasena: string) {
    const respuesta = await firstValueFrom(
      this.http.post<{ token: string }>(`${this.api}/login`, { email, contrasena }),
    );
    this.guardar(respuesta.token);
  }

  // POST /registro → {"token": "..."} (al registrarte ya quedas dentro)
  async registrar(datos: DatosRegistro) {
    const respuesta = await firstValueFrom(
      this.http.post<{ token: string }>(`${this.api}/registro`, datos),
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
