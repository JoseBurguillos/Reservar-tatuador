import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';

import { AuthService } from '../../services/auth.service';
import { mensajeDeError } from '../../services/citas.service';

@Component({
  selector: 'app-login',
  imports: [FormsModule, RouterLink],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {
  private auth = inject(AuthService);
  private router = inject(Router);

  email = '';
  contrasena = '';
  entrando = signal(false);
  error = signal('');

  async entrar() {
    this.entrando.set(true);
    this.error.set('');
    try {
      await this.auth.entrar(this.email, this.contrasena);
      this.router.navigate([this.auth.paginaDeInicio()]); // tatuador → panel · cliente → mis citas
    } catch (e) {
      this.error.set(mensajeDeError(e, 'No se ha podido conectar con la API.'));
    } finally {
      this.entrando.set(false);
    }
  }
}
