import { Routes } from '@angular/router';

import { soloCliente, soloSinSesion, soloTatuador } from './auth';
import { Inicio } from './pages/inicio/inicio';
import { Login } from './pages/login/login';
import { MisCitas } from './pages/mis-citas/mis-citas';
import { Panel } from './pages/panel/panel';
import { Registro } from './pages/registro/registro';
import { Reservar } from './pages/reservar/reservar';

export const routes: Routes = [
  { path: '', component: Inicio, title: 'Estudio de tatuaje' },
  { path: 'reservar', component: Reservar, title: 'Reservar cita' },
  { path: 'login', component: Login, title: 'Entrar', canActivate: [soloSinSesion] },
  { path: 'registro', component: Registro, title: 'Crear cuenta', canActivate: [soloSinSesion] },
  { path: 'mis-citas', component: MisCitas, title: 'Mis citas', canActivate: [soloCliente] }, // 🔒 cliente
  { path: 'panel', component: Panel, title: 'Panel del tatuador', canActivate: [soloTatuador] }, // 🔒 tatuador
  { path: '**', redirectTo: '' }, // cualquier otra dirección → inicio
];
