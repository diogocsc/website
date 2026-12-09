"""Services persistence (JSON file) and default seed content."""

import json
import os
import re
import uuid
from datetime import datetime, timezone

SERVICES_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', 'services.json')

DEFAULT_SERVICES = [
    {
        'id': 'svc-business-analysis',
        'slug': 'analise-de-negocio',
        'title': {
            'pt': 'Análise de Negócio',
            'en': 'Business Analysis',
        },
        'description': {
            'pt': """Neste momento estou a procurar oportunidades como Business Analyst, onde possa aplicar a minha experiência em consultoria IT, facilitação/formação e mediação de conflitos para fazer a ponte entre stakeholders e equipas técnicas.

O meu foco: reuniões de levantamento de requisitos, documentação clara, e protótipos funcionais com recurso a IA.

Se quiseres saber mais ou conversar sobre um projeto, podes usar o formulário de contacto ou enviar-me um email para {email}.""",
            'en': """I am currently looking for opportunities as a Business Analyst, where I can apply my experience in IT consulting, facilitation/training and conflict mediation to bridge stakeholders and technical teams.

My focus: requirements-gathering meetings, clear documentation, and functional prototypes powered by AI.

If you'd like to know more or talk about a project, you can use the contact form or email me at {email}.""",
        },
    },
    {
        'id': 'svc-mediation',
        'slug': 'mediacao-de-conflitos',
        'title': {
            'pt': 'Mediação de Conflitos Civis e Comerciais',
            'en': 'Civil and Commercial Conflict Mediation',
        },
        'description': {
            'pt': """Conflitos fazem parte de qualquer relação — entre sócios, vizinhos, familiares, clientes e fornecedores. O que nem sempre é preciso é um tribunal para os resolver.

A mediação é um processo voluntário, confidencial e rápido, onde um terceiro imparcial — o mediador — vos ajuda a encontrar uma solução que funcione para ambas as partes. Sem vencedores nem vencidos. Com respeito, diálogo e foco no que realmente importa.

**Como funciona**

- **Contacto inicial** — conversamos sobre o conflito, sem compromisso, para perceber se a mediação é adequada.
- **Sessões de mediação** — reunimo-nos (presencialmente no Cowork iogo, em Sintra, ou online) para identificar interesses, esclarecer posições e gerar opções de acordo.
- **Acordo** — se chegaram a uma solução, formalizamo-la por escrito. Se não, cada um segue o seu caminho sem qualquer vínculo.

**Quando pode ser útil**

- Conflitos entre sócios ou acionistas de uma empresa.
- Incumprimento de contratos comerciais (prestações de serviços, fornecimentos, parcerias).
- Conflitos de vizinhança (ruído, limites de propriedade, condomínios).
- Questões familiares (divisão de património, heranças, acordos parentais).
- Conflitos no consumo (entre empresas e clientes).

**Porquê escolher a mediação?**

- **Mais rápida** — resolve-se em semanas, não em anos.
- **Mais barata** — muito menos custos do que um processo judicial.
- **Confidencial** — o que se diz nas sessões não pode ser usado em tribunal.
- **Preserva relações** — ao contrário de um litígio, a mediação não destrói pontes.
- **Vocês decidem** — a solução é vossa, não imposta por um juiz.""",
            'en': """Conflict is part of any relationship — between partners, neighbours, family members, clients and suppliers. What is not always needed is a courtroom to resolve it.

Mediation is a voluntary, confidential and fast process in which an impartial third party — the mediator — helps you find a solution that works for both sides. No winners or losers. With respect, dialogue, and a focus on what truly matters.

**How it works**

- **Initial contact** — we discuss the conflict, with no commitment, to see whether mediation is suitable.
- **Mediation sessions** — we meet (in person at Cowork iogo in Sintra, or online) to identify interests, clarify positions and generate options for agreement.
- **Agreement** — if you reach a solution, we formalise it in writing. If not, each party goes their own way with no further obligation.

**When it can help**

- Conflicts between partners or shareholders of a company.
- Breaches of commercial contracts (service provision, supply, partnerships).
- Neighbourhood disputes (noise, property boundaries, condominiums).
- Family matters (division of assets, inheritance, parenting agreements).
- Consumer disputes (between businesses and clients).

**Why choose mediation?**

- **Faster** — resolved in weeks, not years.
- **Cheaper** — far lower costs than court proceedings.
- **Confidential** — what is said in sessions cannot be used in court.
- **Preserves relationships** — unlike litigation, mediation does not burn bridges.
- **You decide** — the solution is yours, not imposed by a judge.""",
        },
    },
]


def _slugify(text):
    text = (text or '').lower().strip()
    replacements = {
        'á': 'a', 'à': 'a', 'ã': 'a', 'â': 'a',
        'é': 'e', 'ê': 'e',
        'í': 'i',
        'ó': 'o', 'ô': 'o', 'õ': 'o',
        'ú': 'u', 'ü': 'u',
        'ç': 'c',
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-') or 'servico'


def _now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _normalize_localized(value):
    if isinstance(value, dict):
        return {
            'pt': (value.get('pt') or '').strip(),
            'en': (value.get('en') or '').strip(),
        }
    text = (value or '').strip()
    return {'pt': text, 'en': text}


def _ensure_service_shape(raw):
    title = _normalize_localized(raw.get('title'))
    description = _normalize_localized(raw.get('description'))
    slug = (raw.get('slug') or '').strip() or _slugify(title.get('pt') or title.get('en'))
    return {
        'id': raw.get('id') or str(uuid.uuid4()),
        'slug': slug,
        'title': title,
        'description': description,
        'created_at': raw.get('created_at') or _now_iso(),
        'updated_at': raw.get('updated_at') or raw.get('created_at') or _now_iso(),
    }


def load_services():
    if not os.path.exists(SERVICES_FILE):
        services = [_ensure_service_shape(s) for s in DEFAULT_SERVICES]
        save_services(services)
        return services
    with open(SERVICES_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    if isinstance(data, dict):
        items = data.get('services', [])
    else:
        items = data
    return [_ensure_service_shape(s) for s in items]


def save_services(services):
    os.makedirs(os.path.dirname(SERVICES_FILE), exist_ok=True)
    payload = {'services': [_ensure_service_shape(s) for s in services]}
    with open(SERVICES_FILE, 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload['services']


def get_service(service_id):
    for svc in load_services():
        if svc['id'] == service_id:
            return svc
    return None


def create_service(title, description, slug=None):
    services = load_services()
    title_loc = _normalize_localized(title)
    desc_loc = _normalize_localized(description)
    base_slug = (slug or '').strip() or _slugify(title_loc.get('pt') or title_loc.get('en'))
    existing = {s['slug'] for s in services}
    final_slug = base_slug
    n = 2
    while final_slug in existing:
        final_slug = f'{base_slug}-{n}'
        n += 1
    service = _ensure_service_shape({
        'id': str(uuid.uuid4()),
        'slug': final_slug,
        'title': title_loc,
        'description': desc_loc,
        'created_at': _now_iso(),
        'updated_at': _now_iso(),
    })
    services.append(service)
    save_services(services)
    return service


def update_service(service_id, title=None, description=None, slug=None):
    services = load_services()
    for i, svc in enumerate(services):
        if svc['id'] != service_id:
            continue
        if title is not None:
            svc['title'] = _normalize_localized(title)
        if description is not None:
            svc['description'] = _normalize_localized(description)
        if slug is not None and slug.strip():
            new_slug = _slugify(slug)
            others = {s['slug'] for s in services if s['id'] != service_id}
            base = new_slug
            n = 2
            while new_slug in others:
                new_slug = f'{base}-{n}'
                n += 1
            svc['slug'] = new_slug
        svc['updated_at'] = _now_iso()
        services[i] = svc
        save_services(services)
        return svc
    return None


def delete_service(service_id):
    services = load_services()
    new_list = [s for s in services if s['id'] != service_id]
    if len(new_list) == len(services):
        return False
    save_services(new_list)
    return True


def reorder_services(ordered_ids):
    """Persist services in the given id order. Unknown ids are ignored; missing ids appended."""
    if not isinstance(ordered_ids, list):
        raise ValueError('ordered_ids must be a list')
    services = load_services()
    by_id = {s['id']: s for s in services}
    ordered = []
    seen = set()
    for sid in ordered_ids:
        if sid in by_id and sid not in seen:
            ordered.append(by_id[sid])
            seen.add(sid)
    for svc in services:
        if svc['id'] not in seen:
            ordered.append(svc)
    save_services(ordered)
    return ordered


def render_description_html(text, email=None):
    """Lightweight markdown-ish rendering for service descriptions."""
    if not text:
        return ''
    if email:
        text = text.replace('{email}', email)
    else:
        text = text.replace('{email}', 'email')

    lines = text.replace('\r\n', '\n').split('\n')
    html_parts = []
    in_list = False

    def close_list():
        nonlocal in_list
        if in_list:
            html_parts.append('</ul>')
            in_list = False

    def inline_format(s):
        s = s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
        s = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'<em>\1</em>', s)
        # Autolink emails
        s = re.sub(
            r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})',
            r'<a href="mailto:\1">\1</a>',
            s,
        )
        return s

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            close_list()
            continue
        if line.startswith('## '):
            close_list()
            html_parts.append(f'<h3>{inline_format(line[3:])}</h3>')
        elif line.startswith('# '):
            close_list()
            html_parts.append(f'<h3>{inline_format(line[2:])}</h3>')
        elif re.match(r'^\*\*[^*].+[^*]\*\*$', line) and not line.startswith('- '):
            # Standalone bold line treated as subheading (e.g. **Como funciona**)
            close_list()
            inner = line[2:-2]
            html_parts.append(f'<h3>{inline_format(inner)}</h3>')
        elif line.startswith('- ') or line.startswith('* '):
            if not in_list:
                html_parts.append('<ul>')
                in_list = True
            html_parts.append(f'<li>{inline_format(line[2:])}</li>')
        else:
            close_list()
            html_parts.append(f'<p>{inline_format(line)}</p>')

    close_list()
    return '\n'.join(html_parts)


def excerpt(text, max_len=160):
    if not text:
        return ''
    # Strip markdown markers for card preview
    plain = re.sub(r'\*\*(.+?)\*\*', r'\1', text)
    plain = re.sub(r'(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)', r'\1', plain)
    plain = re.sub(r'\{email\}', '', plain)
    plain = ' '.join(plain.split())
    if len(plain) <= max_len:
        return plain
    return plain[: max_len - 1].rstrip() + '…'
