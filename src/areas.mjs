// =============================================================
//  ÁREAS DE PRÁCTICA — contenido de las 5 páginas de área.
//  Se publican en /<slug>/ (por ejemplo /derecho-penal/).
//
//  Reglas de contenido: no citar leyes, no prometer resultados ni
//  plazos, no mostrar precios. El abogado NO es notario.
// =============================================================
import { SERVICES } from './services.mjs';

const tramite = (slug) => {
  const s = SERVICES.find((x) => x.slug === slug);
  return { icon: s.icon, name: s.name, text: s.short, href: `/derecho-civil/${s.slug}/` };
};

export const AREAS = [
  // ---------------------------------------------------------------- CIVIL
  {
    slug: 'derecho-civil',
    name: 'Derecho Civil',
    icon: 'scale',
    phrase: 'Tus trámites legales, claros y bien hechos.',
    seoTitle: 'Abogado civil en Puerto Plata: contratos, divorcios y herederos',
    metaDescription:
      'Abogado de derecho civil en Puerto Plata: contratos de alquiler, actos de venta, divorcios, herederos, traspasos y más. Primera consulta gratis y atención online en todo el país.',
    intro:
      'Muchos momentos importantes de la vida —alquilar o vender una propiedad, divorciarse, recibir una herencia o permitir que un hijo viaje— requieren documentos bien preparados. Le explicamos cada trámite con palabras claras, revisamos sus documentos y le acompañamos ante las instituciones correspondientes, para que todo quede en orden desde el principio.',
    preview: ['Contratos de alquiler y actos de venta', 'Divorcios y determinación de herederos', 'Traspaso de vehículos e inmuebles', 'Permiso de salida del país a menores'],
    servicesTitle: 'Trámites de Derecho Civil',
    servicesIntro: 'Cada trámite tiene su propia página con los documentos que suelen pedirse y el proceso paso a paso.',
    services: SERVICES.map((s) => tramite(s.slug)),
    when: [
      'Va a comprar, vender o alquilar una vivienda, un solar, un local o un vehículo.',
      'Está pasando por un divorcio y quiere proteger sus derechos y los de sus hijos.',
      'Falleció un familiar y necesita poner en orden los bienes de la sucesión.',
      'Una institución le pide una declaración jurada o un documento legal bien redactado.',
      'Su hijo o hija menor de edad viajará al exterior sin uno o ambos padres.',
    ],
    steps: [
      ['Consulta gratis', 'Nos cuenta su situación por WhatsApp o videollamada y le indicamos qué trámite corresponde.'],
      ['Revisión de documentos', 'Revisamos lo que tiene y le decimos con claridad qué documentos faltan.'],
      ['Preparación y gestión', 'Redactamos los documentos y gestionamos el trámite ante la institución correspondiente; cuando hace falta, coordinamos la legalización con un notario público.'],
      ['Entrega y seguimiento', 'Le entregamos su documentación y le explicamos los pasos siguientes.'],
    ],
    faq: [
      ['¿El abogado legaliza firmas o hace actos notariales?', 'No. El Lic. Sandoval es abogado, no notario. Cuando un documento requiere legalización de firmas o un acto notarial, nuestro despacho prepara el documento y coordina la legalización con un notario público.'],
      ['¿Puedo hacer el trámite si no vivo en Puerto Plata?', 'Sí. Gran parte del trabajo se adelanta por WhatsApp y videollamada. Si algún paso requiere su presencia o la firma de un documento, le explicamos cómo hacerlo y lo coordinamos con usted.'],
      ['¿Qué documentos necesito?', 'Depende del trámite. En la página de cada servicio encontrará la lista de documentos que suelen pedirse, y la confirmamos con usted en la consulta gratis.'],
      ['¿Cuánto tarda un trámite civil?', 'Depende del trámite y de los tiempos de cada institución (Registro de Títulos, DGII, tribunales, entre otras). Le damos un estimado realista y le mantenemos informado en cada etapa.'],
    ],
  },

  // --------------------------------------------------------- EMPRESARIAL
  {
    slug: 'derecho-empresarial',
    name: 'Derecho Empresarial',
    subtitle: 'Constitución y formalización de empresas',
    icon: 'briefcase',
    phrase: 'Formaliza y protege tu negocio.',
    seoTitle: 'Constitución de empresas en República Dominicana',
    metaDescription:
      'Constitución y formalización de empresas en República Dominicana: nombre comercial en ONAPI, Registro Mercantil, RNC, DGII, TSS y Ministerio de Trabajo. Consulta gratis desde Puerto Plata.',
    intro:
      'Formalizar su negocio le da respaldo frente a clientes, bancos e instituciones, y le permite crecer con orden. Le acompañamos en todo el proceso de constitución y formalización de su empresa: desde el registro del nombre comercial hasta su inscripción en la DGII, la TSS y el Ministerio de Trabajo, para que pueda operar con tranquilidad.',
    preview: ['Registro de nombre comercial en ONAPI', 'Registro Mercantil y estatutos sociales', 'Inscripción en el RNC y Oficina Virtual DGII', 'Registro en la TSS y el Ministerio de Trabajo'],
    servicesTitle: 'Servicios de constitución y formalización',
    services: [
      { icon: 'tag', name: 'Registro de nombre comercial en ONAPI', text: 'Verificamos la disponibilidad del nombre y gestionamos su registro ante ONAPI.' },
      { icon: 'book', name: 'Registro Mercantil', text: 'Gestionamos la inscripción de la empresa ante la Cámara de Comercio y Producción.' },
      { icon: 'docPen', name: 'Redacción de estatutos sociales', text: 'Redactamos los estatutos que regulan el funcionamiento de la sociedad.' },
      { icon: 'team', name: 'Nómina de socios / accionistas', text: 'Preparamos la nómina con los datos y la participación de cada socio o accionista.' },
      { icon: 'idCard', name: 'Inscripción en el RNC', text: 'Gestionamos la inscripción de la empresa y la obtención del acta y el certificado de RNC.' },
      { icon: 'laptop', name: 'Creación de la Oficina Virtual en la DGII', text: 'Le ayudamos a habilitar el acceso de la empresa a la Oficina Virtual de la DGII.' },
      { icon: 'receipt', name: 'Solicitud de comprobantes fiscales', text: 'Gestionamos la solicitud de comprobantes fiscales para que la empresa pueda facturar.' },
      { icon: 'shield', name: 'Registro de la empresa en la TSS', text: 'Registramos la empresa en la Tesorería de la Seguridad Social como empleador.' },
      { icon: 'stamp', name: 'Registro en el Ministerio de Trabajo', text: 'Gestionamos el registro de la empresa ante el Ministerio de Trabajo.' },
    ],
    related: ['constitucion-de-companias', 'registro-de-nombres-comerciales'],
    when: [
      'Tiene un negocio informal y quiere formalizarlo.',
      'Va a iniciar un emprendimiento, solo o con socios.',
      'Necesita facturar con comprobantes fiscales o contratar empleados formalmente.',
      'Su empresa ya existe, pero le faltan registros ante la DGII, la TSS o el Ministerio de Trabajo.',
    ],
    steps: [
      ['Consulta gratis', 'Conocemos su negocio, sus socios y lo que necesita para operar.'],
      ['Nombre y estructura', 'Verificamos el nombre comercial y definimos la estructura de la sociedad.'],
      ['Documentos y registros', 'Redactamos estatutos y nómina, y gestionamos el Registro Mercantil y el RNC.'],
      ['Puesta en marcha', 'Habilitamos la Oficina Virtual de la DGII, los comprobantes fiscales y los registros en la TSS y el Ministerio de Trabajo.'],
    ],
    faq: [
      ['¿Qué necesito para constituir una empresa?', 'Para empezar, las cédulas (o pasaportes) de los socios, el nombre que desea para la empresa, su domicilio y una idea del capital y de cómo se repartirá entre los socios. En la consulta gratis le indicamos la lista completa para su caso.'],
      ['¿Debo registrar primero el nombre comercial?', 'Por lo general, sí: el registro del nombre comercial en ONAPI es uno de los primeros pasos, porque ese nombre se usa luego en los documentos de la sociedad y en los demás registros.'],
      ['¿Pueden ayudarme si mi empresa ya está constituida?', 'Sí. Podemos encargarnos solo de los pasos que le falten, como la Oficina Virtual de la DGII, los comprobantes fiscales o los registros en la TSS y el Ministerio de Trabajo.'],
      ['¿Puedo formalizar mi empresa sin estar en Puerto Plata?', 'Sí. Coordinamos el proceso por WhatsApp y videollamada, y le indicamos cuándo se necesita su firma o algún documento original.'],
    ],
  },

  // ------------------------------------------------------ ADMINISTRATIVO
  {
    slug: 'derecho-administrativo',
    name: 'Derecho Administrativo',
    icon: 'columns',
    phrase: 'Asesoría y representación legal en el ámbito administrativo.',
    seoTitle: 'Abogado administrativo en República Dominicana',
    metaDescription:
      'Abogado de derecho administrativo en República Dominicana: recursos administrativos, Tribunal Superior Administrativo, contrataciones públicas, función pública y acceso a la información. Consulta gratis.',
    intro:
      'Cuando una institución pública toma una decisión que le afecta —una sanción, la negación de un permiso, una cancelación o un silencio que no se resuelve—, usted tiene vías para defender sus derechos. Le asesoramos y representamos frente a la Administración Pública, tanto en la vía administrativa como ante el Tribunal Superior Administrativo.',
    preview: ['Recursos administrativos y reclamaciones', 'Litigios ante el Tribunal Superior Administrativo', 'Contrataciones públicas', 'Función pública y acceso a la información'],
    servicesTitle: 'Servicios de Derecho Administrativo',
    services: [
      { icon: 'docPen', name: 'Recursos administrativos y reclamaciones', text: 'Recursos de reconsideración y jerárquicos, impugnación de resoluciones y reclamaciones ante instituciones públicas.' },
      { icon: 'gavel', name: 'Litigios contencioso-administrativos', text: 'Representación ante el Tribunal Superior Administrativo (TSA) y demandas contra actos administrativos.' },
      { icon: 'clipboard', name: 'Asesoría en contrataciones públicas', text: 'Asesoría y representación en procesos de licitación, revisión de contratos y reclamaciones en contrataciones del Estado.' },
      { icon: 'idCard', name: 'Derecho de la función pública', text: 'Defensa y asesoría en procedimientos disciplinarios, cancelaciones y derechos de servidores públicos.' },
      { icon: 'eye', name: 'Transparencia y acceso a la información pública', text: 'Solicitudes de información pública y reclamaciones por su denegación.' },
      { icon: 'stamp', name: 'Permisos, licencias y responsabilidad del Estado', text: 'Gestión y reclamaciones por permisos, licencias, sanciones y daños causados por la Administración Pública.' },
    ],
    when: [
      'Una institución pública le impuso una sanción o dictó una resolución que considera injusta.',
      'Le negaron, suspendieron o no le responden un permiso o una licencia.',
      'Es servidor público y enfrenta un procedimiento disciplinario o una cancelación.',
      'Participa en una licitación o tiene un contrato con el Estado y surgió un conflicto.',
      'Solicitó información pública y se la negaron o no le respondieron.',
    ],
    steps: [
      ['Consulta gratis', 'Escuchamos su caso y revisamos la decisión o la situación con la institución.'],
      ['Análisis del expediente', 'Estudiamos los documentos y le explicamos las vías disponibles y sus plazos.'],
      ['Recurso o reclamación', 'Preparamos y presentamos el recurso, la reclamación o la demanda que corresponda.'],
      ['Representación y seguimiento', 'Le representamos ante la institución o el tribunal y le informamos de cada avance.'],
    ],
    faq: [
      ['¿Qué es un recurso administrativo?', 'Es la vía para pedirle a la propia Administración que revise una decisión que le afecta, ya sea ante la misma autoridad que la dictó (reconsideración) o ante su superior (jerárquico). Le orientamos sobre cuál conviene en su caso.'],
      ['¿Hay plazos para reclamar?', 'Sí. Los recursos y las demandas tienen plazos que pueden ser cortos. Por eso le recomendamos consultarnos tan pronto reciba la decisión o la notificación.'],
      ['¿Qué hago si una institución no responde mi solicitud de información?', 'Puede reclamar. Le ayudamos a preparar la solicitud o la reclamación por la falta de respuesta o por la denegación de la información.'],
      ['¿Atienden a servidores públicos?', 'Sí. Asesoramos y defendemos a servidores públicos en procedimientos disciplinarios, cancelaciones y en la defensa de sus derechos.'],
    ],
  },

  // ---------------------------------------------------------------- PENAL
  {
    slug: 'derecho-penal',
    name: 'Derecho Penal',
    icon: 'gavel',
    phrase: 'Defendemos tus derechos, protegemos tu libertad.',
    tags: ['Defensa', 'Estrategia', 'Resultados'],
    theme: 'penal',
    seoTitle: 'Abogado penal en Puerto Plata: defensa penal y medidas de coerción',
    metaDescription:
      'Abogado penal en Puerto Plata: defensa en procesos penales, audiencias, medidas de coerción, hábeas corpus, apelación y casación, y asistencia a víctimas. Consulta gratis por WhatsApp.',
    intro:
      'Enfrentar un proceso penal, propio o de un familiar, genera preocupación e incertidumbre. Le ofrecemos una defensa técnica, cercana y diligente en todas las etapas del proceso, con una estrategia pensada para su caso y comunicación directa con el abogado. También asistimos a víctimas y querellantes que buscan hacer valer sus derechos.',
    preview: ['Defensa en todas las etapas del proceso', 'Medidas de coerción y hábeas corpus', 'Recursos de apelación y casación', 'Asistencia a víctimas y querellantes'],
    servicesTitle: 'Servicios de Derecho Penal',
    services: [
      { icon: 'shield', name: 'Defensa en procesos penales', text: 'Defensa técnica en procesos penales en todas sus etapas, desde la investigación hasta el juicio.' },
      { icon: 'gavel', name: 'Asistencia en audiencias y recursos', text: 'Le acompañamos y representamos en las audiencias y en los recursos que se presenten.' },
      { icon: 'unlock', name: 'Medidas de coerción y hábeas corpus', text: 'Defensa en audiencias de medidas de coerción y acciones de hábeas corpus.' },
      { icon: 'appeal', name: 'Recursos de apelación y casación', text: 'Preparación y presentación de recursos de apelación y casación contra decisiones judiciales.' },
      { icon: 'heartHand', name: 'Asistencia a víctimas y querellantes', text: 'Representación de víctimas y querellantes para que su voz sea escuchada en el proceso.' },
      { icon: 'briefcase', name: 'Asesoría penal integral', text: 'Asesoría penal preventiva y de defensa para personas físicas y jurídicas.' },
    ],
    when: [
      'Usted o un familiar fue detenido, citado o está siendo investigado.',
      'Tiene una audiencia de medida de coerción o necesita revisar la medida impuesta.',
      'Quiere recurrir una decisión judicial mediante apelación o casación.',
      'Fue víctima de un delito y quiere presentar una querella o darle seguimiento.',
      'Su empresa necesita orientación para prevenir o enfrentar un riesgo penal.',
    ],
    steps: [
      ['Contacto inmediato', 'Escríbanos por WhatsApp; en casos penales actuamos con prioridad.'],
      ['Análisis del caso', 'Revisamos los hechos, la acusación o la denuncia y los documentos disponibles.'],
      ['Estrategia de defensa', 'Le explicamos con claridad sus opciones y definimos juntos la estrategia.'],
      ['Representación y seguimiento', 'Le representamos en audiencias y recursos, y le informamos de cada paso.'],
    ],
    faq: [
      ['¿Atienden casos penales con urgencia?', 'Sí. Si usted o un familiar fue detenido o tiene una audiencia próxima, escríbanos de inmediato por WhatsApp. Damos prioridad a los casos penales urgentes, según disponibilidad. [VERIFICAR]'],
      ['¿Qué hago si un familiar fue detenido?', 'Mantenga la calma, anote dónde se encuentra y qué autoridad lo detuvo, y contáctenos cuanto antes. Toda persona tiene derecho a ser asistida por un abogado desde el inicio del proceso.'],
      ['¿Pueden representarme si soy víctima de un delito?', 'Sí. Asistimos a víctimas y querellantes en la presentación de la querella y durante todo el proceso.'],
      ['¿Pueden garantizarme un resultado?', 'Ningún abogado puede garantizar el resultado de un proceso. Lo que sí le garantizamos es una defensa diligente, comprometida y una comunicación clara en cada etapa.'],
    ],
  },

  // -------------------------------------------------------------- LABORAL
  {
    slug: 'derecho-laboral',
    name: 'Derecho Laboral',
    subtitle: 'Servicios de Iguala Laboral',
    icon: 'team',
    phrase: 'Servicios de iguala laboral para tu empresa.',
    seoTitle: 'Abogado laboral en Puerto Plata: iguala laboral para empresas',
    metaDescription:
      'Abogado laboral en Puerto Plata: iguala laboral para empresas, contratación y desvinculación de empleados, expedientes, Ministerio de Trabajo y representación ante tribunales. Consulta gratis.',
    intro:
      'La iguala laboral es un acuerdo de acompañamiento legal continuo para su empresa: en lugar de buscar un abogado cada vez que surge un problema, cuenta con asesoría permanente para manejar sus relaciones laborales con orden, prevenir conflictos y responder a tiempo cuando se presentan.',
    preview: ['Contratación y desvinculación de empleados', 'Manejo y revisión de expedientes laborales', 'Comunicaciones al Ministerio de Trabajo', 'Representación ante tribunales'],
    servicesTitle: 'Servicios incluidos en la iguala',
    serviceGroups: [
      {
        title: 'Área laboral',
        services: [
          { icon: 'folder', name: 'Manejo de expedientes', text: 'Organizamos y llevamos los expedientes laborales de su personal.' },
          { icon: 'docX', name: 'Terminación de contratos laborales', text: 'Le orientamos y preparamos la documentación para terminar contratos de trabajo.' },
          { icon: 'userPlus', name: 'Contratación de empleados', text: 'Preparamos los contratos y documentos para incorporar nuevo personal.' },
          { icon: 'userMinus', name: 'Desvinculación de empleados', text: 'Le acompañamos en el proceso de desvinculación para hacerlo de forma correcta.' },
          { icon: 'mail', name: 'Comunicaciones al Ministerio de Trabajo', text: 'Redactamos y gestionamos las comunicaciones que deban enviarse al Ministerio de Trabajo.' },
          { icon: 'search', name: 'Revisión de expedientes laborales', text: 'Revisamos los expedientes existentes y le señalamos qué conviene corregir o completar.' },
        ],
      },
      {
        title: 'Área legal',
        services: [
          { icon: 'gavel', name: 'Representación ante tribunales', text: 'Representamos a su empresa ante los tribunales civiles y laborales.' },
          { icon: 'docPen', name: 'Redacción de documentos legales', text: 'Redactamos los documentos legales que su empresa necesite en el día a día.' },
          { icon: 'chatLegal', name: 'Asesoría legal', text: 'Consultas legales continuas para tomar decisiones con respaldo.' },
        ],
      },
    ],
    cta: 'Contáctanos e infórmate sobre nuestras ofertas.',
    when: [
      'Su empresa contrata personal con frecuencia y quiere hacerlo de forma ordenada.',
      'Necesita terminar un contrato o desvincular a un empleado y quiere hacerlo correctamente.',
      'Sus expedientes laborales están incompletos o desorganizados.',
      'Recibió una demanda o una citación y necesita representación.',
      'Prefiere contar con un abogado de confianza de forma continua y no solo en emergencias.',
    ],
    steps: [
      ['Consulta gratis', 'Conocemos su empresa, su personal y sus necesidades legales.'],
      ['Diagnóstico', 'Revisamos sus expedientes y procesos laborales actuales.'],
      ['Propuesta de iguala', 'Le presentamos una propuesta de acompañamiento adaptada a su empresa.'],
      ['Acompañamiento continuo', 'Atendemos sus consultas y gestiones laborales y legales de forma permanente.'],
    ],
    faq: [
      ['¿Qué es una iguala laboral?', 'Es un acuerdo por el cual su empresa cuenta con acompañamiento legal continuo en materia laboral y legal, en lugar de contratar un abogado cada vez que surge una necesidad.'],
      ['¿La iguala es solo para empresas grandes?', 'No. Se adapta al tamaño y a las necesidades de cada empresa, incluidos pequeños negocios y emprendimientos con pocos empleados.'],
      ['¿Qué incluye la iguala?', 'Puede incluir los servicios del área laboral y del área legal que ve en esta página. El alcance exacto se define con usted según lo que su empresa necesita.'],
      ['¿Cómo empiezo?', 'Escríbanos por WhatsApp para una consulta gratis. Conocemos su empresa y le presentamos una propuesta sin compromiso.'],
    ],
  },
];

export const areaBySlug = Object.fromEntries(AREAS.map((a) => [a.slug, a]));
