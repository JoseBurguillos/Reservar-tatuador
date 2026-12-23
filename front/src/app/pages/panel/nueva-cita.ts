import { DatePipe } from '@angular/common';
import { Component, inject, linkedSignal, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';

import { CitasService, calcularFin, mensajeDeError } from '../../services/citas.service';

// Formulario del panel: el tatuador apunta la cita de alguien que ha llamado o ha ido al estudio
@Component({
  selector: 'app-nueva-cita',
  imports: [FormsModule, DatePipe],
  templateUrl: './nueva-cita.html',
  styleUrl: './nueva-cita.css',
})
export class NuevaCita {
  private citasService = inject(CitasService);

  creada = output<void>(); // avisa al panel de que hay una cita nueva

  hoy = new Date().toISOString().slice(0, 10);
  fecha = signal('');
  duracion = signal(1);

  // Las horas libres se vuelven a pedir solas al cambiar el día o la duración
  huecos = this.citasService.huecos(this.fecha, this.duracion);

  // Si cambia el día o la duración, la hora elegida se borra (puede que ya no quepa)
  hora = linkedSignal<string | null>(() => {
    this.fecha();
    this.duracion();
    return null;
  });

  nombre = '';
  telefono = '';
  zona = '';
  tamanoCm = 10;
  presupuesto: number | null = null;
  descripcion = '';

  enviando = signal(false);
  error = signal('');

  async guardar() {
    const inicio = this.hora();
    if (!inicio) return;

    this.enviando.set(true);
    this.error.set('');
    try {
      await this.citasService.crearDesdePanel({
        nombre: this.nombre.trim(),
        telefono: this.telefono,
        inicio,
        fin: calcularFin(inicio, this.duracion()),
        descripcion: this.descripcion || null,
        zona: this.zona.trim(),
        tamano_cm: this.tamanoCm,
        presupuesto: this.presupuesto,
      });
      this.creada.emit();
    } catch (e) {
      this.error.set(mensajeDeError(e, 'No se ha podido guardar la cita. Revisa los datos.'));
      this.huecos.reload(); // por si alguien ha cogido ese hueco mientras tanto
    } finally {
      this.enviando.set(false);
    }
  }
}
