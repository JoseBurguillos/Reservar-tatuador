import { Routes } from '@angular/router';

import { soloCliente, soloSinSesion, soloTatuador } from './auth';
import { Inicio } from './pages/inicio/inicio';
import { Login } from './pages/login/login';
import { MisCitas } from './pages/mis-citas/mis-citas';
import { Panel } from './pages/panel/panel';
import { Reservar } from './pages/reservar/reservar';

export const routes: Routes = [
  { path: '', component: Inicio, title: 'Tinta. Estudio de tatuaje con cita previa' },
  { path: 'reservar', component: Reservar, title: 'Reservar cita · Tinta.', canActivate: [soloCliente] }, // 🔒 cliente
  { path: 'login', component: Login, title: 'Entrar · Tinta.', canActivate: [soloSinSesion] },
  { path: 'registro', redirectTo: 'login' }, // ya no hay registro: se entra con el código de WhatsApp
  { path: 'mis-citas', component: MisCitas, title: 'Mis citas · Tinta.', canActivate: [soloCliente] }, // 🔒 cliente
  { path: 'panel', component: Panel, title: 'Panel del tatuador · Tinta.', canActivate: [soloTatuador] }, // 🔒 tatuador
  { path: '**', redirectTo: '' }, // cualquier otra dirección → inicio
];
