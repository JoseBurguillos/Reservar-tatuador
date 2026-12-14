import { Routes } from '@angular/router';

import { Inicio } from './pages/inicio/inicio';
import { Panel } from './pages/panel/panel';
import { Reservar } from './pages/reservar/reservar';

export const routes: Routes = [
  { path: '', component: Inicio, title: 'Estudio de tatuaje' },
  { path: 'reservar', component: Reservar, title: 'Reservar cita' },
  { path: 'panel', component: Panel, title: 'Panel del tatuador' },
  { path: '**', redirectTo: '' }, // cualquier otra dirección → inicio
];
