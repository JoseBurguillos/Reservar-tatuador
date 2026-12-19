import { HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';

import { AuthService } from './services/auth.service';

// GUARDS: los "porteros" de cada página.
// Ojo: solo esconden páginas. La seguridad de verdad está en la API (403 si no tienes permiso).

// /panel → solo el tatuador
export const soloTatuador: CanActivateFn = () => {
  const auth = inject(AuthService);
  if (auth.esTatuador()) return true;
  return inject(Router).createUrlTree([auth.conectado() ? '/mis-citas' : '/login']);
};

// /mis-citas → solo clientes
export const soloCliente: CanActivateFn = () => {
  const auth = inject(AuthService);
  if (auth.esCliente()) return true;
  return inject(Router).createUrlTree([auth.conectado() ? '/panel' : '/login']);
};

// /login y /registro → si ya estás dentro, no tiene sentido: te manda a tu página
export const soloSinSesion: CanActivateFn = () => {
  const auth = inject(AuthService);
  return auth.conectado() ? inject(Router).createUrlTree([auth.paginaDeInicio()]) : true;
};

// INTERCEPTOR: pega el token a TODAS las peticiones que salen hacia la API,
// para no tener que añadirlo a mano en cada llamada del servicio
export const ponerToken: HttpInterceptorFn = (peticion, siguiente) => {
  const token = inject(AuthService).token();
  if (token) {
    peticion = peticion.clone({ setHeaders: { Authorization: `Bearer ${token}` } });
  }
  return siguiente(peticion);
};
