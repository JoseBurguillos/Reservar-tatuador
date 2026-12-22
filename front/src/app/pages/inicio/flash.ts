// Las piezas del flash, dibujadas solo con trazos (paths) para que la aguja pueda tatuarlas.
// Cada pieza: trazos de línea, una zona de color que aparece al pasar el ratón (tinte)
// y puntos de dotwork.

export interface Pieza {
  numero: string;
  nombre: string;
  medida: string;
  trazos: string[];
  tinte: string;
  puntos: [number, number][];
}

// Un círculo como path
export function circulo(cx: number, cy: number, r: number) {
  return `M${cx - r} ${cy} a${r} ${r} 0 1 0 ${2 * r} 0 a${r} ${r} 0 1 0 ${-2 * r} 0`;
}

// Un pétalo: una elipse girada alrededor del centro de la flor (ox, oy)
export function petalo(ox: number, oy: number, distancia: number, rx: number, ry: number, grados: number) {
  const a = (grados * Math.PI) / 180;
  const cx = ox + distancia * Math.sin(a);
  const cy = oy - distancia * Math.cos(a);
  const x1 = cx - ry * -Math.sin(a);
  const y1 = cy - ry * Math.cos(a);
  const x2 = cx + ry * -Math.sin(a);
  const y2 = cy + ry * Math.cos(a);
  const r = (n: number) => n.toFixed(2);
  return `M${r(x1)} ${r(y1)} A${rx} ${ry} ${grados} 1 0 ${r(x2)} ${r(y2)} A${rx} ${ry} ${grados} 1 0 ${r(x1)} ${r(y1)}`;
}

function flor(ox: number, oy: number, n: number, distancia: number, rx: number, ry: number, giro = 0) {
  const petalos: string[] = [];
  for (let i = 0; i < n; i++) petalos.push(petalo(ox, oy, distancia, rx, ry, giro + (360 / n) * i));
  return petalos;
}

// La pieza grande del inicio: daga atravesando una flor (viewBox 0 0 240 320)
export const piezaHero = {
  trazos: [
    // hoja de la daga y su vaceo
    'M120 34 L131 188 L120 206 L109 188 Z',
    'M120 48 L120 194',
    // guarda
    'M80 210 C98 200 142 200 160 210 C142 218 98 218 80 210 Z',
    // empuñadura con su cordón
    'M112 216 L112 264 M128 216 L128 264',
    'M112 226 L128 232 M112 238 L128 244 M112 250 L128 256',
    circulo(120, 275, 10),
    // tallo que se enrosca en la hoja
    'M62 296 C52 250 84 214 108 180 C126 154 150 132 168 116',
    'M86 236 C70 226 60 230 52 218 C66 212 80 220 86 236',
    'M140 140 C150 154 164 156 172 150 C166 138 150 134 140 140',
    // la flor
    ...flor(176, 88, 6, 20, 10, 18, 15),
    circulo(176, 88, 6),
  ],
  // zonas de negro sólido: se rellenan cuando la aguja termina la línea
  solidos: [
    'M120 34 L131 188 L120 206 Z',
    'M86 236 C70 226 60 230 52 218 C64 219 76 226 86 236 Z',
    'M140 140 C150 154 164 156 172 150 C160 149 149 146 140 140 Z',
    circulo(120, 275, 6),
  ],
  centro: circulo(176, 88, 6), // el corazón de la flor, en burdeos
  // dotwork: sombra de la hoja y pequeñas estrellas
  puntos: [
    [116, 70], [117, 82], [115, 94], [117, 106], [115, 118], [117, 130], [115, 142], [117, 154], [115, 166], [117, 178],
    [52, 60], [58, 54], [48, 52], [196, 196], [202, 190], [190, 204], [64, 120],
  ] as [number, number][],
};

// La hoja de flash (viewBox 0 0 120 120)
export const piezasFlash: Pieza[] = [
  {
    numero: '01',
    nombre: 'Luna creciente',
    medida: '6 cm',
    trazos: [
      'M72 24 A38 38 0 1 0 72 96 A30 30 0 1 1 72 24 Z',
      'M90 36 l2 6 l6 2 l-6 2 l-2 6 l-2 -6 l-6 -2 l6 -2 Z',
      'M96 70 l1.4 4 l4 1.4 l-4 1.4 l-1.4 4 l-1.4 -4 l-4 -1.4 l4 -1.4 Z',
    ],
    tinte: 'M72 24 A38 38 0 1 0 72 96 A30 30 0 1 1 72 24 Z',
    puntos: [[46, 44], [42, 54], [41, 64], [43, 74], [48, 83], [84, 60], [80, 92]],
  },
  {
    numero: '02',
    nombre: 'Daga',
    medida: '10 cm',
    trazos: [
      'M60 14 L66 68 L60 76 L54 68 Z',
      'M60 22 L60 70',
      'M42 80 C52 75 68 75 78 80 C68 84 52 84 42 80 Z',
      'M56 84 L56 102 M64 84 L64 102',
      'M56 89 L64 92 M56 95 L64 98',
      circulo(60, 107, 4.5),
    ],
    tinte: 'M70 44 C73 50 73 54 70 56 C67 54 67 50 70 44 Z',
    puntos: [[58, 34], [58, 44], [58, 54], [62, 28], [62, 40]],
  },
  {
    numero: '03',
    nombre: 'Flor silvestre',
    medida: '8 cm',
    trazos: [
      ...flor(60, 42, 5, 13, 7, 12),
      'M60 55 C57 74 63 90 60 110',
      'M60 88 C68 80 76 82 80 74 C70 72 63 78 60 88 Z',
      'M60 98 C52 92 44 94 40 88 C48 84 56 90 60 98 Z',
    ],
    tinte: circulo(60, 42, 4.5),
    puntos: [[60, 42], [48, 66], [72, 64], [42, 30], [78, 26]],
  },
  {
    numero: '04',
    nombre: 'Corazón con cinta',
    medida: '7 cm',
    trazos: [
      'M60 96 C30 74 26 48 42 41 C52 37 60 45 60 52 C60 45 68 37 78 41 C94 48 90 74 60 96 Z',
      'M30 60 L90 60 L90 74 L30 74 Z',
      'M30 62 L20 62 L24 68 L20 74 L30 74',
      'M90 62 L100 62 L96 68 L100 74 L90 74',
    ],
    tinte: 'M60 96 C30 74 26 48 42 41 C52 37 60 45 60 52 C60 45 68 37 78 41 C94 48 90 74 60 96 Z',
    puntos: [[46, 50], [50, 47], [44, 55], [60, 22], [52, 26], [68, 26]],
  },
  {
    numero: '05',
    nombre: 'Geometría',
    medida: '9 cm',
    trazos: [
      circulo(44, 60, 27),
      circulo(76, 60, 27),
      'M60 14 L60 106',
      'M17 60 L103 60',
      circulo(60, 60, 5),
    ],
    tinte: 'M60 38.3 A27 27 0 0 1 60 81.7 A27 27 0 0 1 60 38.3 Z',
    puntos: [[60, 8], [60, 112], [10, 60], [110, 60], [30, 46], [90, 74], [30, 74], [90, 46]],
  },
  {
    numero: '06',
    nombre: 'Llave antigua',
    medida: '9 cm',
    trazos: [
      circulo(60, 30, 13),
      circulo(60, 30, 5),
      'M60 43 L60 106',
      'M60 90 L72 90 L72 96 L66 96 M60 100 L70 100 L70 106',
      'M52 52 C56 48 64 48 68 52',
    ],
    tinte: circulo(60, 30, 5),
    puntos: [[44, 20], [76, 20], [44, 40], [76, 40], [52, 70], [68, 78]],
  },
];

// El adorno fino que se tatúa bajo cada título de sección (viewBox 0 0 140 14)
export const adorno = [
  'M2 7 C24 1 44 13 66 7 C82 3 96 3 110 7',
  'M116 7 L122 2 L128 7 L122 12 Z',
];

// ─── La misma rama en cada estilo (viewBox 0 0 120 120) ─────────────────────
// Así se ve la diferencia entre estilos sin tener que leerla.
const tallo = 'M60 112 C57 84 63 52 60 26';
const hojas: [number, number][] = [
  // altura en el tallo y giro
  [96, 58], [88, -58], [74, 54], [66, -54], [52, 48], [44, -48], [30, 0],
];
const ramaHojas = hojas.map(([y, giro]) => petalo(60, y, 13, 4.6, 12, giro));

// Dotwork: puntos repartidos en espiral dentro de cada hoja, más juntos cerca del tallo
function punteado(): [number, number][] {
  const puntos: [number, number][] = [];
  for (const [y, giro] of hojas) {
    const a = (giro * Math.PI) / 180;
    for (let i = 0; i < 56; i++) {
      const radio = Math.sqrt(i / 56);
      const angulo = i * 2.39996; // ángulo áureo: reparte sin que se noten filas
      const largo = radio * Math.sin(angulo);
      if (largo > 0 && i % 2) continue; // media hoja con la mitad de puntos: ahí está la luz
      const x = radio * Math.cos(angulo) * 4.8;
      const dist = 13 + 12 * largo;
      puntos.push([60 + dist * Math.sin(a) + x * Math.cos(a), y - dist * Math.cos(a) + x * Math.sin(a)]);
    }
  }
  for (let y = 32; y <= 112; y += 3.2) puntos.push([60, y]);
  return puntos;
}

export const muestras = {
  linea: [tallo, ...ramaHojas],
  negro: ramaHojas,
  tallo,
  puntos: punteado(),
  // la palabra «rama», trazada a mano
  letra: [
    'M6 74 C12 66 15 56 17 47 C20 53 26 49 29 52 C25 60 23 72 29 73 C33 73 35 68 37 63',
    'M54 53 C46 44 36 54 36 64 C36 76 47 76 53 62 L56 49 C52 62 52 73 57 73 C61 73 64 67 66 60 L69 49 L64 74 C67 60 73 47 78 49 C82 51 78 64 76 74 C79 60 85 47 90 49 C94 51 88 73 94 73 C97 73 99 68 100 63',
    'M117 53 C109 44 99 54 99 64 C99 76 110 76 116 62 L119 49 C115 62 115 73 120 73 C126 73 130 64 136 58',
    'M20 92 C50 84 90 84 124 90',
  ],
};
