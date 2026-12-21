import { Component, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute, Router } from '@angular/router';

import { AuthService } from '../../services/auth.service';
import { mensajeDeError } from '../../services/citas.service';

// telefono → codigo: el cliente entra con un código de WhatsApp
// tatuador: correo y contraseña, como siempre
type Paso = 'telefono' | 'codigo' | 'tatuador';

@Component({
  selector: 'app-login',
  imports: [FormsModule],
  templateUrl: './login.html',
  styleUrl: './login.css',
})
export class Login {
  private auth = inject(AuthService);
  private router = inject(Router);

  // La página que quería ver antes de que le pidiéramos entrar (?volver=/reservar)
  volver = inject(ActivatedRoute).snapshot.queryParamMap.get('volver');

  paso = signal<Paso>('telefono');
  faltaNombre = signal(false); // primera vez: le pedimos el nombre junto al código
  cargando = signal(false);
  error = signal('');
  aviso = signal('');

  telefono = '';
  codigo = '';
  nombre = '';
  email = '';
  contrasena = '';

  // Paso 1: pedir el código (también sirve para "Reenviar código")
  async enviarCodigo() {
    await this.intentar(async () => {
      await this.auth.pedirCodigo(this.telefono);
      this.codigo = '';
      this.paso.set('codigo');
      this.aviso.set('Código enviado. Mira tu WhatsApp.');
    });
  }

  // Paso 2: comprobar el código
  async verificar() {
    await this.intentar(async () => {
      const nombre = this.faltaNombre() ? this.nombre : null;
      const resultado = await this.auth.verificarCodigo(this.telefono, this.codigo, nombre);
      if (resultado === 'falta_nombre') {
        this.faltaNombre.set(true); // el código sigue valiendo: solo falta el nombre
        return;
      }
      this.router.navigateByUrl(this.auth.destinoTrasEntrar(this.volver));
    });
  }

  async entrarTatuador() {
    await this.intentar(async () => {
      await this.auth.entrarTatuador(this.email, this.contrasena);
      this.router.navigateByUrl(this.auth.destinoTrasEntrar(this.volver));
    });
  }

  irA(paso: Paso) {
    this.paso.set(paso);
    this.error.set('');
    this.aviso.set('');
    this.faltaNombre.set(false);
  }

  // Lo común a los tres botones: "cargando", limpiar el error y enseñarlo si falla
  private async intentar(accion: () => Promise<void>) {
    this.cargando.set(true);
    this.error.set('');
    this.aviso.set('');
    try {
      await accion();
    } catch (e) {
      this.error.set(mensajeDeError(e, 'No se ha podido conectar con la API.'));
    } finally {
      this.cargando.set(false);
    }
  }
}
