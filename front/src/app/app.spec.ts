import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';

import { App } from './app';

// Pinta la app y devuelve los textos del menú: ['Reservar', 'Entrar']
async function textosDelMenu(): Promise<string[]> {
  const fixture = TestBed.createComponent(App);
  await fixture.whenStable();
  const menu: HTMLElement = fixture.nativeElement.querySelector('nav');
  return [...menu.querySelectorAll('a, button')].map((enlace) => enlace.textContent!.trim());
}

// Un token inventado: el front solo lee lo que lleva dentro (la firma la comprueba la API)
function tokenDe(rol: string): string {
  const datos = { rol, nombre: 'Prueba', telefono: null, exp: Date.now() / 1000 + 3600 };
  return `cabecera.${btoa(JSON.stringify(datos))}.firma`;
}

describe('App', () => {
  beforeEach(() => {
    localStorage.clear();
    TestBed.configureTestingModule({
      imports: [App],
      providers: [provideRouter([])], // el menú usa routerLink, así que necesita un router
    });
  });

  afterEach(() => localStorage.clear());

  it('sin sesión, el menú deja reservar y entrar', async () => {
    expect(await textosDelMenu()).toEqual(['Reservar', 'Entrar']);
  });

  it('el tatuador ve su panel, pero no "Reservar"', async () => {
    localStorage.setItem('token', tokenDe('tatuador'));
    expect(await textosDelMenu()).toEqual(['Panel', 'Salir']);
  });
});
