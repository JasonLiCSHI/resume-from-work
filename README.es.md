# Resume from Work

[English](README.md) | [中文](README.zh-CN.md) | [日本語](README.ja.md) | [한국어](README.ko.md) | **Español** | [Français](README.fr.md) | [Deutsch](README.de.md)

> **Convierte el trabajo que ya has hecho en un currículum que puedas respaldar, y adáptalo a cada oferta sin empezar de cero.**

[![GitHub stars](https://img.shields.io/github/stars/JasonLiCSHI/resume-from-work?style=social)](https://github.com/JasonLiCSHI/resume-from-work/stargazers)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Lo más difícil de escribir un currículum no es elegir una plantilla, sino recordar qué fue importante, decidir qué logros puedes afirmar de verdad y encontrar la relación entre tu experiencia y el puesto. Esta Skill reúne la experiencia dispersa en currículums antiguos, notas personales, Git y, de forma opcional, gestores de incidencias. Indica si cada requisito está **respaldado, parcialmente cubierto o pendiente de evidencia**, y redacta solo con tus contribuciones personales confirmadas. No inventa datos sin respaldo ni presenta logros del equipo como si fueran individuales.

## Cómo usarla en tres pasos

1. **Organiza lo que hiciste**: parte de tu currículum actual, notas o una lista de experiencia confirmada. Si hace falta, consulta Git o incidencias opcionales para verificar qué hiciste tú y qué resultados obtuvo.
2. **Entiende el puesto**: proporciona la descripción del puesto, un enlace público o simplemente el rol que buscas. Si no hay descripción, se indicará claramente que se trata de una inferencia.
3. **Escribe una versión más ajustada**: selecciona y ordena la experiencia para ese rol, y obtén borradores en chino e inglés. Los puntos pendientes de verificar aparecen en una página privada de revisión.

**El beneficio es reducir trabajo repetido y mostrar con claridad y honestidad la relación con el puesto, no añadir otra plantilla compleja.**

Copia la [carpeta `resume-from-work`](.github/skills/resume-from-work) en un cliente compatible con Agent Skills para probarla con datos ficticios. Tus repositorios privados e incidencias se leen en tu terminal local; las incidencias son opcionales. Sin token ni incidencias, puedes seguir usando tu currículum, notas y Git. Por defecto genera Markdown y HTML de una columna listo para imprimir localmente. Consulta la [guía de recopilación](.github/skills/resume-from-work/references/collection.md) para ver los pasos completos.

## Opcional: continuar con AI Job Search

La transferencia opcional solo crea y revisa en local un anexo de evidencias. Este proyecto no sube datos ni modifica perfiles de AI Job Search. El comando `/setup` de [AI Job Search](https://github.com/ai-job-search-dev/ai-job-search) importa el `.tex` revisado de `documents/cv/`, pero escribe datos personales del candidato en archivos de perfil controlados por Git. Usa una copia de trabajo privada y no subas datos de candidatos a un repositorio público ni a un fork público. Después de `/setup`, puedes usar los comandos existentes `/apply`, `/interview` y `/outcome` de AI Job Search. Son comandos del proyecto original; este proyecto no ofrece búsqueda de empleo, seguimiento de candidaturas, validación de PDF ni automatización de entrevistas, y no tiene afiliación ni respaldo de AI Job Search. Consulta las [salvaguardas y comandos de transferencia](.github/skills/resume-from-work/references/tailoring.md).

## Arquitectura

Recopilador Git → grafo de código local opcional en SQLite → el agente relaciona la experiencia confirmada con un puesto → el renderizador local genera el currículum y una página de revisión independiente. **No depende de ningún MCP externo ni descarga temas de terceros; los datos de resultados inciertos los confirmas tú, nunca se rellenan con suposiciones.**

Dale una estrella, prueba el ejemplo ficticio y cuéntanos qué paso te ayuda más y qué debería mejorar.

Este repositorio tiene licencia MIT. La licencia solo se aplica a este proyecto, no a AI Job Search.
