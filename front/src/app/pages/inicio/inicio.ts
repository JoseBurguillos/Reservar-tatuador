import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-inicio',
  imports: [RouterLink],
  templateUrl: './inicio.html',
  styleUrl: './inicio.css',
})
export class Inicio {
  // Los pasos de "Cómo funciona"
  pasos = [
    { numero: '01', titulo: 'Elige día y hora', texto: 'Ves los huecos libres reales de la agenda, sin llamar ni esperar respuesta.' },
    { numero: '02', titulo: 'Cuéntanos tu idea', texto: 'Zona, tamaño y, si la tienes, la foto del diseño. Si no sabes qué hacerte, te asesoramos.' },
    { numero: '03', titulo: 'Recibe el presupuesto', texto: 'El tatuador revisa tu diseño y confirma la cita con un precio orientativo.' },
  ];

  estilos = ['Blackwork', 'Fine line', 'Realismo', 'Lettering', 'Tradicional', 'Geométrico'];
}
