import { NgTemplateOutlet } from '@angular/common';
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

import { Tatuar } from '../../tatuar';
import { adorno, muestras, piezaHero, piezasFlash } from './flash';

@Component({
  selector: 'app-inicio',
  imports: [RouterLink, NgTemplateOutlet, Tatuar],
  templateUrl: './inicio.html',
  styleUrl: './inicio.css',
})
export class Inicio {
  hero = piezaHero;
  flash = piezasFlash;
  adorno = adorno;
  muestras = muestras; // la misma rama dibujada en cada estilo
  luna = piezasFlash[0]; // la pieza que cierra la página

  estilos = [
    { nombre: 'Fine line', texto: 'Líneas de una sola aguja. Piezas pequeñas y delicadas que envejecen bien.' },
    { nombre: 'Blackwork', texto: 'Negro sólido y contraste fuerte. Para piezas que se leen de lejos.' },
    { nombre: 'Dotwork', texto: 'Sombras hechas punto a punto, sin degradados de máquina.' },
    { nombre: 'Lettering', texto: 'Letra dibujada a mano para cada palabra, no fuentes de ordenador.' },
  ];

  // El proceso, en orden
  pasos = [
    { titulo: 'Cita', texto: 'Eliges un hueco libre en la agenda desde la web o por WhatsApp.' },
    { titulo: 'Diseño', texto: 'Me cuentas la idea, la zona y el tamaño. Te mando un presupuesto y, si lo aceptas, la cita queda confirmada.' },
    { titulo: 'Sesión', texto: 'Una persona cada vez, material desechable y sin prisas.' },
    { titulo: 'Cuidado', texto: 'Te llevas por escrito cómo curarlo. Si algo no va bien, me escribes.' },
  ];
}
