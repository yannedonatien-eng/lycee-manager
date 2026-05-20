# ============================================================
#  apps/communication/sms.py
#
#  Service de messagerie multi-canal pour les parents d'élèves.
#
#  CANAUX SUPPORTÉS :
#  SMS : orange | moov | airtel | console
#  WHATSAPP : Meta Cloud API | console
#
#  CONFIGURATION .env :
#  SMS_PROVIDER=console
#  SMS_API_KEY=votre_cle
#  SMS_SENDER_ID=LYCEE_WPO
#  WHATSAPP_TOKEN=EAAxxxxxxxx
#  WHATSAPP_PHONE_ID=1234567890
# ============================================================

import logging
from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


def _normaliser_numero(telephone):
    """Normalise vers +226XXXXXXXX"""
    if not telephone:
        return None
    tel = (telephone.strip()
           .replace(' ', '').replace('-', '')
           .replace('(', '').replace(')', ''))
    if tel.startswith('+226'):
        digits = tel[4:]
    elif tel.startswith('00226'):
        digits = tel[5:]
    elif tel.startswith('226') and len(tel) == 11:
        digits = tel[3:]
    else:
        digits = tel
    if len(digits) == 8 and digits.isdigit():
        return f"+226{digits}"
    logger.warning(f"Numéro invalide : {telephone}")
    return None


def _get_tuteur(eleve):
    """Récupère le tuteur principal d'un élève"""
    lien = eleve.liens_familiaux.filter(est_principal=True).first()
    return lien.tuteur if lien else None


def _logger_msg(telephone, message, eleve, type_sms, canal,
                succes, reference, erreur):
    try:
        from .models import LogSMS
        kwargs = dict(
            telephone=telephone, message=message, eleve=eleve,
            type_sms=type_sms, succes=succes,
            reference=reference, erreur=erreur,
        )
        # Ajoute le canal seulement si le champ existe
        try:
            LogSMS.objects.create(canal=canal, **kwargs)
        except Exception:
            LogSMS.objects.create(**kwargs)
    except Exception as e:
        logger.warning(f"Log impossible: {e}")


# ============================================================
#  SMS
# ============================================================

def envoyer_sms(telephone, message, eleve=None, type_sms='autre'):
    telephone = _normaliser_numero(telephone)
    if not telephone:
        return {'succes': False, 'message': 'Numéro invalide', 'reference': ''}
    if len(message) > 320:
        message = message[:317] + '...'

    provider = getattr(settings, 'SMS_PROVIDER', 'console')
    if provider == 'orange':
        r = _sms_orange(telephone, message)
    elif provider == 'moov':
        r = _sms_moov(telephone, message)
    elif provider == 'airtel':
        r = _sms_airtel(telephone, message)
    else:
        r = _sms_console(telephone, message)

    _logger_msg(telephone, message, eleve, type_sms, 'sms',
                r['succes'], r.get('reference', ''),
                r.get('message', '') if not r['succes'] else '')
    return r


def _sms_console(telephone, message):
    print(f"\n{'='*60}\n📱 SMS SIMULÉ\n   À     : {telephone}\n   Texte : {message}\n{'='*60}\n")
    return {'succes': True, 'message': 'SMS simulé',
            'reference': f"SIM-{timezone.now().strftime('%Y%m%d%H%M%S')}"}


def _sms_orange(telephone, message):
    try:
        import requests
        r = requests.post(
            "https://api.orange.com/smsmessaging/v1/outbound/tel%3A%2B226/requests",
            json={'outboundSMSMessageRequest': {
                'address': f'tel:{telephone}',
                'senderAddress': 'tel:+226',
                'senderName': getattr(settings, 'SMS_SENDER_ID', 'LYCEE'),
                'outboundSMSTextMessage': {'message': message},
            }},
            headers={'Authorization': f'Bearer {getattr(settings, "SMS_API_KEY", "")}',
                     'Content-Type': 'application/json'},
            timeout=10
        )
        if r.status_code == 201:
            return {'succes': True, 'message': 'OK Orange', 'reference': ''}
        return {'succes': False, 'message': f"Orange {r.status_code}", 'reference': ''}
    except Exception as e:
        return {'succes': False, 'message': str(e), 'reference': ''}


def _sms_moov(telephone, message):
    try:
        import requests
        r = requests.post(
            getattr(settings, 'SMS_API_URL', 'https://sms.moov.bf/api/send'),
            data={'apikey': getattr(settings, 'SMS_API_KEY', ''),
                  'to': telephone, 'from': getattr(settings, 'SMS_SENDER_ID', 'LYCEE'),
                  'message': message},
            timeout=10
        )
        return {'succes': r.status_code == 200, 'message': f"Moov {r.status_code}", 'reference': ''}
    except Exception as e:
        return {'succes': False, 'message': str(e), 'reference': ''}


def _sms_airtel(telephone, message):
    try:
        import requests
        tok = requests.post("https://openapiuat.airtel.africa/auth/oauth2/token", data={
            'client_id': getattr(settings, 'SMS_API_KEY', ''),
            'client_secret': getattr(settings, 'SMS_API_SECRET', ''),
            'grant_type': 'client_credentials',
        }, timeout=10)
        if tok.status_code != 200:
            return {'succes': False, 'message': 'Auth Airtel échouée', 'reference': ''}
        token = tok.json().get('access_token', '')
        r = requests.post("https://openapiuat.airtel.africa/sms/v1/message",
                          json={'message': {'text': message}, 'to': telephone,
                                'from': getattr(settings, 'SMS_SENDER_ID', 'LYCEE')},
                          headers={'Authorization': f'Bearer {token}',
                                   'Content-Type': 'application/json'}, timeout=10)
        return {'succes': r.status_code == 200, 'message': f"Airtel {r.status_code}", 'reference': ''}
    except Exception as e:
        return {'succes': False, 'message': str(e), 'reference': ''}


# ============================================================
#  WHATSAPP (Meta Cloud API)
# ============================================================

def envoyer_whatsapp(telephone, message, eleve=None, type_msg='autre',
                     template_name=None, template_params=None):
    """
    Envoie un message WhatsApp via Meta Cloud API.

    MODE TEXTE LIBRE (dans la fenêtre de 24h) :
        envoyer_whatsapp(telephone, "Votre message...")

    MODE TEMPLATE (toujours possible, même sans historique) :
        envoyer_whatsapp(
            telephone,
            message="",
            template_name="absence_eleve",
            template_params=["KABORÉ Ablassé", "18/05/2026"]
        )

    CONFIGURATION .env :
        WHATSAPP_TOKEN=EAAxxxxxxxx
        WHATSAPP_PHONE_ID=123456789
    """
    telephone = _normaliser_numero(telephone)
    if not telephone:
        return {'succes': False, 'message': 'Numéro invalide', 'reference': ''}

    token = getattr(settings, 'WHATSAPP_TOKEN', '')

    if not token or token == 'console':
        r = _wa_console(telephone, message, template_name, template_params)
    elif template_name:
        r = _wa_template(telephone, template_name, template_params or [], token)
    else:
        r = _wa_texte(telephone, message, token)

    _logger_msg(telephone, message or f"[{template_name}]", eleve, type_msg,
                'whatsapp', r['succes'], r.get('reference', ''),
                r.get('message', '') if not r['succes'] else '')
    return r


def _wa_console(telephone, message, template_name, template_params):
    print(f"\n{'='*60}\n💬 WHATSAPP SIMULÉ\n   À : {telephone}")
    if template_name:
        print(f"   Template : {template_name} | Params : {template_params}")
    else:
        print(f"   Message  : {message}")
    print(f"{'='*60}\n")
    return {'succes': True, 'message': 'WhatsApp simulé',
            'reference': f"WA-{timezone.now().strftime('%Y%m%d%H%M%S')}"}


def _wa_texte(telephone, message, token):
    """Message texte libre (fenêtre 24h après dernier message du contact)"""
    try:
        import requests
        phone_id = getattr(settings, 'WHATSAPP_PHONE_ID', '')
        r = requests.post(
            f"https://graph.facebook.com/v18.0/{phone_id}/messages",
            json={
                'messaging_product': 'whatsapp',
                'recipient_type':    'individual',
                'to':                telephone,
                'type':              'text',
                'text':              {'preview_url': False, 'body': message},
            },
            headers={'Authorization': f'Bearer {token}',
                     'Content-Type': 'application/json'},
            timeout=10
        )
        data = r.json()
        if r.status_code == 200:
            msg_id = data.get('messages', [{}])[0].get('id', '')
            return {'succes': True, 'message': 'WhatsApp envoyé', 'reference': msg_id}
        erreur = data.get('error', {}).get('message', str(r.status_code))
        return {'succes': False, 'message': erreur, 'reference': ''}
    except Exception as e:
        return {'succes': False, 'message': str(e), 'reference': ''}


def _wa_template(telephone, template_name, params, token):
    """
    Envoie via un template WhatsApp pré-approuvé par Meta.

    Les templates sont créés dans le Meta Business Manager et doivent
    être approuvés avant utilisation (délai ~24-48h).

    Exemple de template "absence_eleve" (à créer dans Meta) :
        Corps : "Bonjour {{1}} ! Votre enfant {{2}} était absent(e) le {{3}}."
        Params: ["M. KABORÉ", "Ablassé", "18/05/2026"]
    """
    try:
        import requests
        phone_id = getattr(settings, 'WHATSAPP_PHONE_ID', '')
        langue   = getattr(settings, 'WHATSAPP_LANGUAGE', 'fr')

        components = []
        if params:
            components.append({
                'type':       'body',
                'parameters': [{'type': 'text', 'text': str(p)} for p in params],
            })

        r = requests.post(
            f"https://graph.facebook.com/v18.0/{phone_id}/messages",
            json={
                'messaging_product': 'whatsapp',
                'to':      telephone,
                'type':    'template',
                'template': {
                    'name':       template_name,
                    'language':   {'code': langue},
                    'components': components,
                },
            },
            headers={'Authorization': f'Bearer {token}',
                     'Content-Type': 'application/json'},
            timeout=10
        )
        data = r.json()
        if r.status_code == 200:
            msg_id = data.get('messages', [{}])[0].get('id', '')
            return {'succes': True,
                    'message': f'Template "{template_name}" envoyé',
                    'reference': msg_id}
        erreur = data.get('error', {}).get('message', str(r.status_code))
        return {'succes': False, 'message': erreur, 'reference': ''}
    except Exception as e:
        return {'succes': False, 'message': str(e), 'reference': ''}


# ============================================================
#  ENVOI MULTI-CANAL
# ============================================================

def envoyer_message_parent(telephone, message, eleve=None,
                           type_msg='autre', canal='auto'):
    """
    Envoie via le meilleur canal disponible.

    canal='auto'     → WhatsApp d'abord, SMS en fallback
    canal='sms'      → SMS uniquement
    canal='whatsapp' → WhatsApp uniquement
    canal='les_deux' → Envoie sur les deux canaux
    """
    resultats = {'sms': None, 'whatsapp': None}

    if canal == 'sms':
        resultats['sms'] = envoyer_sms(telephone, message, eleve, type_msg)

    elif canal == 'whatsapp':
        resultats['whatsapp'] = envoyer_whatsapp(telephone, message, eleve, type_msg)

    elif canal == 'les_deux':
        resultats['sms']      = envoyer_sms(telephone, message, eleve, type_msg)
        resultats['whatsapp'] = envoyer_whatsapp(telephone, message, eleve, type_msg)

    else:  # auto
        wa = envoyer_whatsapp(telephone, message, eleve, type_msg)
        resultats['whatsapp'] = wa
        if not wa['succes']:
            resultats['sms'] = envoyer_sms(telephone, message, eleve, type_msg)

    succes = any(r and r['succes'] for r in resultats.values())
    return {'succes': succes, 'resultats': resultats}


# ============================================================
#  MESSAGES PRÉDÉFINIS
# ============================================================

def sms_absence(eleve, date_absence, tuteur=None, canal='auto'):
    if not tuteur:
        tuteur = _get_tuteur(eleve)
    if not tuteur or not tuteur.telephone:
        return {'succes': False, 'message': 'Pas de tuteur avec téléphone'}
    msg = (f"Bonjour ! Votre enfant {eleve.prenom} {eleve.nom} "
           f"etait absent(e) le {date_absence.strftime('%d/%m/%Y')}. "
           f"Merci de contacter l'administration. - Lycee")
    return envoyer_message_parent(tuteur.telephone, msg, eleve, 'absence', canal)


def sms_relance_paiement(eleve, solde_restant, tuteur=None, canal='auto'):
    if not tuteur:
        tuteur = _get_tuteur(eleve)
    if not tuteur or not tuteur.telephone:
        return {'succes': False, 'message': 'Pas de tuteur avec téléphone'}
    msg = (f"Frais de scolarite de {eleve.prenom} {eleve.nom} : "
           f"solde de {int(solde_restant):,} FCFA restant. "
           f"Merci de regulariser. - Administration").replace(',', ' ')
    return envoyer_message_parent(tuteur.telephone, msg, eleve, 'paiement', canal)


def sms_bulletin_disponible(eleve, periode, tuteur=None, canal='auto'):
    if not tuteur:
        tuteur = _get_tuteur(eleve)
    if not tuteur or not tuteur.telephone:
        return {'succes': False, 'message': 'Pas de tuteur avec téléphone'}
    msg = (f"Le bulletin du {periode} de {eleve.prenom} {eleve.nom} "
           f"est disponible au secretariat. - Lycee")
    return envoyer_message_parent(tuteur.telephone, msg, eleve, 'note', canal)


def sms_convocation(eleve, motif, date_rdv, tuteur=None, canal='auto'):
    if not tuteur:
        tuteur = _get_tuteur(eleve)
    if not tuteur or not tuteur.telephone:
        return {'succes': False, 'message': 'Pas de tuteur avec téléphone'}
    msg = (f"Convocation le {date_rdv.strftime('%d/%m/%Y')} "
           f"a l'administration concernant {eleve.prenom} {eleve.nom}. "
           f"Motif : {motif}. - Direction")
    return envoyer_message_parent(tuteur.telephone, msg, eleve, 'convocation', canal)


def envoyer_sms_classe(classe, annee_scolaire, message,
                       type_sms='autre', canal='auto'):
    """Envoie à tous les tuteurs d'une classe"""
    from apps.eleves.models import Inscription

    inscriptions = Inscription.objects.filter(
        classe=classe, annee_scolaire=annee_scolaire, actif=True
    ).select_related('eleve').prefetch_related('eleve__liens_familiaux__tuteur')

    envoyes = echecs = sans_tel = 0

    for insc in inscriptions:
        tuteur = _get_tuteur(insc.eleve)
        if not tuteur or not tuteur.telephone:
            sans_tel += 1
            continue
        r = envoyer_message_parent(
            tuteur.telephone, message, insc.eleve, type_sms, canal
        )
        if r['succes']:
            envoyes += 1
        else:
            echecs += 1

    return {'envoyes': envoyes, 'echecs': echecs,
            'sans_tel': sans_tel, 'total': inscriptions.count()}
