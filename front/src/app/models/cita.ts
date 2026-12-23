// "Reflejo" en Angular de los modelos de Python (modelos.py)

// Lo que devuelve la API: la cita tal y como está guardada
export interface Cita {
  id: number;
  cliente_id: number;
  inicio: string;            // las fechas llegan como texto: "2026-12-14T10:00:00"
  fin: string;
  descripcion: string | null;
  zona: string;
  tamano_cm: number;
  imagen: string | null;     // ruta de la foto: "imagenes/cita_1.jpg"
  estado: 'pendiente' | 'presupuestada' | 'confirmada' | 'cancelada' | 'completada';
  presupuesto: number | null;
}

// La cita como la ve el tatuador en su panel: además trae el nombre del cliente
export interface CitaPanel extends Cita {
  cliente_nombre: string;
}

// Lo que enviamos para crear una cita (CitaNueva en Python)
export interface CitaNueva {
  nombre: string;
  telefono: string;
  inicio: string;
  fin: string;
  descripcion: string | null;
  zona: string;
  tamano_cm: number;
}

// La que apunta el tatuador desde el panel: además puede llevar el precio (CitaPanelNueva en Python)
export interface CitaPanelNueva extends CitaNueva {
  presupuesto: number | null;
}
