import { AfterViewInit, Directive, ElementRef, OnDestroy, inject, input } from '@angular/core';

/**
 * [tatuar] — dibuja un SVG como si lo trazara la aguja.
 *
 *   <svg tatuar="carga" ...>   se tatúa al cargar (el hero)
 *   <svg tatuar="scroll" ...>  se tatúa una sola vez, al entrar en pantalla
 *
 * Solo se trazan los elementos con [data-trazo]. Se anima stroke-dashoffset (el trazo),
 * transform (la punta) y opacity (el sangrado). Nada de layout.
 */
@Directive({ selector: '[tatuar]' })
export class Tatuar implements AfterViewInit, OnDestroy {
  readonly cuando = input<'carga' | 'scroll'>('carga', { alias: 'tatuar' });
  readonly duracion = input(1500, { alias: 'tatuarDuracion' }); // ms en total, pausas incluidas

  private svg: SVGSVGElement = inject(ElementRef).nativeElement;
  private animaciones: Animation[] = [];
  private observador?: IntersectionObserver;
  private frame = 0;
  private terminado = false;
  private deprisa = false; // el usuario ha interactuado: terminar ya

  ngAfterViewInit() {
    const trazos = [...this.svg.querySelectorAll<SVGGeometryElement>('[data-trazo]')];
    if (!trazos.length) return;

    // Movimiento reducido: sin aguja ni trazo; aparece ya dibujado con un fundido corto
    if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
      this.svg.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 200, easing: 'ease-out' });
      return;
    }

    // Lo que va después de la línea (dotwork) espera escondido
    this.svg.querySelectorAll<SVGElement>('[data-tras]').forEach((e) => (e.style.opacity = '0'));

    // Escondemos cada trazo "dentro de su propio guion"
    const largos = trazos.map((t) => t.getTotalLength());
    trazos.forEach((t, i) => {
      t.style.strokeDasharray = `${largos[i]}`;
      t.style.strokeDashoffset = `${largos[i]}`;
    });

    if (this.cuando() === 'scroll') {
      this.observador = new IntersectionObserver(
        ([entrada]) => {
          if (!entrada.isIntersecting) return;
          this.observador?.disconnect(); // una sola vez
          this.trazar(trazos, largos);
        },
        { threshold: 0.6 },
      );
      this.observador.observe(this.svg);
    } else {
      // Cualquier interacción completa el dibujo al momento: nunca bloquea
      addEventListener('pointerdown', this.acelerar, { once: true });
      addEventListener('keydown', this.acelerar, { once: true });
      requestAnimationFrame(() => this.trazar(trazos, largos));
    }
  }

  ngOnDestroy() {
    this.terminado = true;
    this.observador?.disconnect();
    cancelAnimationFrame(this.frame);
    this.animaciones.forEach((a) => a.cancel());
    removeEventListener('pointerdown', this.acelerar);
    removeEventListener('keydown', this.acelerar);
  }

  private acelerar = () => {
    this.deprisa = true;
    this.animaciones.forEach((a) => a.finish());
  };

  private async trazar(trazos: SVGGeometryElement[], largos: number[]) {
    const total = largos.reduce((a, b) => a + b, 0);
    const tiempoTrazo = this.duracion() * 0.85; // el 15 % restante, en pequeñas pausas entre trazos
    const pausa = (this.duracion() * 0.15) / Math.max(1, trazos.length - 1);
    const punta = this.crearPunta();

    // Todos los trazos van en la misma línea de tiempo: cada uno empieza (delay)
    // cuando acaba el anterior más una pausa. Así la duración total es fija.
    let inicio = 0;
    this.animaciones = trazos.map((trazo, i) => {
      const duracion = Math.max(60, (tiempoTrazo * largos[i]) / total);
      const anim = trazo.animate(escalonado(largos[i]), { duration: duracion, delay: inicio, fill: 'forwards' });
      inicio += duracion + pausa;
      return anim;
    });
    if (this.deprisa) this.animaciones.forEach((a) => a.finish());

    this.seguir(punta, trazos, largos);
    await Promise.all(this.animaciones.map((a) => a.finished)).catch(() => undefined);

    cancelAnimationFrame(this.frame);
    punta.remove(); // la vibración se detiene en seco
    if (!this.terminado) this.fijar(trazos);
  }

  // La punta: un punto de tinta diminuto que vibra (la vibración es CSS: .aguja-punta)
  private crearPunta() {
    const ns = 'http://www.w3.org/2000/svg';
    const grupo = document.createElementNS(ns, 'g');
    const punto = document.createElementNS(ns, 'circle');
    punto.setAttribute('r', '1.8');
    punto.setAttribute('class', 'aguja-punta');
    grupo.appendChild(punto);
    return grupo;
  }

  // Mueve la punta al final de lo ya dibujado del trazo que está en marcha, frame a frame
  private seguir(punta: SVGGElement, trazos: SVGGeometryElement[], largos: number[]) {
    const paso = () => {
      const i = this.animaciones.findIndex((a) => a.playState !== 'finished');
      if (i === -1) return;
      const trazo = trazos[i];
      if (punta.parentNode !== trazo.parentNode) trazo.parentNode!.appendChild(punta);
      const quedan = parseFloat(getComputedStyle(trazo).strokeDashoffset) || 0;
      const p = trazo.getPointAtLength(Math.max(0, largos[i] - quedan));
      const propio = trazo.getAttribute('transform') ?? ''; // por si el trazo está girado
      punta.setAttribute('transform', `${propio} translate(${p.x} ${p.y})`);
      this.frame = requestAnimationFrame(paso);
    };
    paso();
  }

  // Sangrado: una copia desenfocada que se desvanece mientras la línea gana opacidad
  private fijar(trazos: SVGGeometryElement[]) {
    this.animaciones.forEach((a) => a.cancel());
    this.animaciones = [];
    trazos.forEach((t) => (t.style.strokeDashoffset = '0'));

    const ns = 'http://www.w3.org/2000/svg';
    const sangrado = document.createElementNS(ns, 'g');
    sangrado.setAttribute('class', 'aguja-sangrado');
    trazos.forEach((t) => sangrado.appendChild(t.cloneNode(true)));
    this.svg.appendChild(sangrado);

    const fuera = sangrado.animate([{ opacity: 0.6 }, { opacity: 0 }], {
      duration: 550,
      easing: 'cubic-bezier(0.23, 1, 0.32, 1)',
    });
    trazos.forEach((t) =>
      t.animate([{ opacity: 0.72 }, { opacity: 1 }], { duration: 550, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' }),
    );
    fuera.finished.then(() => sangrado.remove()).catch(() => sangrado.remove());

    // El dotwork aparece cuando la línea ya está fijada
    this.svg.querySelectorAll<SVGElement>('[data-tras]').forEach((e) => {
      e.style.opacity = '';
      e.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 400, easing: 'cubic-bezier(0.23, 1, 0.32, 1)' });
    });
  }
}

// Avance escalonado: tramos rápidos con dos pequeñas paradas, como una mano que traza
function escalonado(largo: number): Keyframe[] {
  const tramos: [number, number][] = [
    [0, 1],
    [0.34, 0.6],
    [0.4, 0.58], // parada
    [0.72, 0.22],
    [0.78, 0.2], // parada
    [1, 0],
  ];
  return tramos.map(([offset, queda]) => ({
    offset,
    strokeDashoffset: `${largo * queda}`,
    easing: 'cubic-bezier(0.23, 1, 0.32, 1)',
  }));
}
