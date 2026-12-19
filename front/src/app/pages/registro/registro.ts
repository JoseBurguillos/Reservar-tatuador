import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../services/auth.service';
import { mensajeDeError } from '../../services/citas.service';

@Component({
  selector: 'app-registro',
  imports: [FormsModule, RouterLink],
  templateUrl: './registro.html',
  styleUrl: '../login/login.css', // mismo aspecto que el login
})
export class Registro {
  private auth = inject(AuthService);
  private router = inject(Router);

  nombre = '';
  telefono = '';
  email = '';
  contrasena = '';
  enviando = signal(false);
  error = signal('');

  async registrar() {
    this.enviando.set(true);
    this.error.set('');
    try {
      await this.auth.registrar({
        nombre: this.nombre,
        telefono: this.telefono,
        email: this.email,
        contrasena: this.contrasena,
      });
      this.router.navigate(['/mis-citas']); // al registrarte ya estás dentro
    } catch (e) {
      this.error.set(mensajeDeError(e, 'Revisa los datos e inténtalo de nuevo.'));
    } finally {
      this.enviando.set(false);
    }
  }
}
