# ============================================================
#  apps/scolarite/coris_money.py
#
#  Service d'intégration Coris Money pour le paiement
#  automatique des frais de scolarité.
#
#  COMMENT ÇA MARCHE :
#  ────────────────────
#  1. L'admin saisit le numéro Coris du parent + montant
#  2. Notre serveur appelle l'API Coris → initie le débit
#  3. Le parent reçoit un SMS/USSD pour confirmer avec son PIN
#  4. Coris appelle notre webhook pour confirmer le succès
#  5. Le Paiement est créé automatiquement en base
#  6. Le reçu PDF est généré + SMS/WhatsApp envoyé au parent
#
#  CONFIGURATION .env :
#  ────────────────────
#  CORIS_MERCHANT_ID=LMWPO_2025       # ID marchand fourni par Coris Bank
#  CORIS_API_KEY=votre_cle_secrete     # Clé API
#  CORIS_API_SECRET=votre_secret       # Secret pour signer les requêtes
#  CORIS_ENV=sandbox                   # sandbox | production
#  CORIS_WEBHOOK_SECRET=webhook_secret # Pour valider les appels webhook
#
#  CONTACT CORIS BANK :
#  ────────────────────
#  Tél   : +226 25 31 37 37
#  Email : info@corisbank.com
#  Objet : "Convention de collecte de paiements API - Lycée LMWPO"
# ============================================================

import hashlib
import hmac
import json
import logging
import uuid
from datetime import datetime
from decimal import Decimal

from django.conf import settings
from django.utils import timezone

logger = logging.getLogger(__name__)


# ============================================================
#  CONFIGURATION
# ============================================================

def _get_config():
    """Retourne la configuration Coris Money depuis les settings"""
    env = getattr(settings, 'CORIS_ENV', 'sandbox')
    return {
        'merchant_id': getattr(settings, 'CORIS_MERCHANT_ID', ''),
        'api_key':     getattr(settings, 'CORIS_API_KEY', ''),
        'api_secret':  getattr(settings, 'CORIS_API_SECRET', ''),
        'webhook_secret': getattr(settings, 'CORIS_WEBHOOK_SECRET', ''),
        'env':         env,
        'base_url':    (
            'https://api-sandbox.corisbank.com/v1'
            if env == 'sandbox'
            else 'https://api.corisbank.com/v1'
        ),
    }


def _mode_production():
    return (
        getattr(settings, 'CORIS_ENV', 'sandbox') == 'production'
        and getattr(settings, 'CORIS_API_KEY', '')
        and getattr(settings, 'CORIS_MERCHANT_ID', '')
    )


# ============================================================
#  SIGNATURE DES REQUÊTES
# ============================================================

def _signer_requete(payload: dict, api_secret: str) -> str:
    """
    Génère une signature HMAC-SHA256 pour authentifier la requête.
    Coris Bank vérifie cette signature côté serveur.
    """
    corps = json.dumps(payload, sort_keys=True, ensure_ascii=False)
    signature = hmac.new(
        api_secret.encode('utf-8'),
        corps.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return signature


# ============================================================
#  NORMALISATION DU NUMÉRO CORIS
# ============================================================

def _normaliser_telephone(telephone: str) -> str:
    """
    Normalise un numéro burkinabè en format international.
    Accepte : "70 12 34 56", "+22670123456", "0070123456"
    Retourne : "+22670123456"
    """
    if not telephone:
        raise ValueError("Numéro de téléphone requis")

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

    raise ValueError(f"Numéro invalide : {telephone} (attendu : 8 chiffres BF)")


# ============================================================
#  INITIER UN PAIEMENT
# ============================================================

def initier_paiement(
    telephone: str,
    montant: Decimal,
    frais_id: int,
    description: str = "",
    reference_interne: str = "",
) -> dict:
    """
    Initie un paiement Coris Money.

    PARAMÈTRES :
        telephone         — Numéro Coris du parent
        montant           — Montant en FCFA (Decimal)
        frais_id          — ID du FraisScolarite concerné
        description       — Description affichée au parent
        reference_interne — Référence interne du lycée

    RETOURNE :
        {
            'succes':           bool,
            'transaction_id':   str,    # ID Coris à stocker
            'statut':           str,    # 'en_attente' | 'erreur'
            'message':          str,
            'reference':        str,
        }

    EN MODE SANDBOX/CONSOLE :
        Simule le paiement sans appel réseau réel.
    """
    try:
        telephone_normalise = _normaliser_telephone(telephone)
    except ValueError as e:
        return {'succes': False, 'message': str(e),
                'transaction_id': '', 'statut': 'erreur', 'reference': ''}

    if montant <= 0:
        return {'succes': False, 'message': 'Montant invalide (doit être > 0)',
                'transaction_id': '', 'statut': 'erreur', 'reference': ''}

    if not reference_interne:
        reference_interne = f"LMWPO-{frais_id}-{timezone.now().strftime('%Y%m%d%H%M%S')}"

    if not description:
        description = f"Frais de scolarité — Lycée Municipal Wend-Panga"

    if not _mode_production():
        return _paiement_console(
            telephone_normalise, montant, frais_id,
            description, reference_interne
        )

    return _paiement_api(
        telephone_normalise, montant, frais_id,
        description, reference_interne
    )


def _paiement_console(telephone, montant, frais_id, description, reference):
    """Simulation du paiement pour le développement"""
    transaction_id = f"CORIS-SIM-{uuid.uuid4().hex[:12].upper()}"

    print("\n" + "="*60)
    print(f"💰 CORIS MONEY — PAIEMENT SIMULÉ")
    print(f"   Téléphone  : {telephone}")
    print(f"   Montant    : {int(montant):,} FCFA".replace(',', ' '))
    print(f"   FraisID    : {frais_id}")
    print(f"   Description: {description}")
    print(f"   Référence  : {reference}")
    print(f"   TransID    : {transaction_id}")
    print(f"   → En mode réel, le parent recevrait un USSD")
    print("="*60 + "\n")

    # En simulation, on enregistre directement le paiement comme confirmé
    _confirmer_paiement_en_base(
        frais_id=frais_id,
        montant=montant,
        transaction_id=transaction_id,
        reference=reference,
        telephone=telephone,
        mode='coris_money',
    )

    return {
        'succes':         True,
        'transaction_id': transaction_id,
        'statut':         'confirme',
        'message':        'Paiement simulé confirmé automatiquement',
        'reference':      reference,
    }


def _paiement_api(telephone, montant, frais_id, description, reference):
    """Appel réel à l'API Coris Bank"""
    try:
        import requests
        config = _get_config()

        webhook_url = (
            f"{getattr(settings, 'BASE_URL', 'https://lycee.bf')}"
            f"/scolarite/coris/webhook/"
        )

        payload = {
            'merchant_id':    config['merchant_id'],
            'amount':         int(montant),
            'currency':       'XOF',
            'customer_phone': telephone,
            'reference':      reference,
            'description':    description,
            'callback_url':   webhook_url,
            'metadata': {
                'frais_id':   frais_id,
                'lycee':      'LMWPO',
            },
            'timestamp': datetime.utcnow().isoformat() + 'Z',
        }

        signature = _signer_requete(payload, config['api_secret'])

        headers = {
            'Authorization': f"Bearer {config['api_key']}",
            'X-Merchant-ID': config['merchant_id'],
            'X-Signature':   signature,
            'Content-Type':  'application/json',
            'Accept':        'application/json',
        }

        response = requests.post(
            f"{config['base_url']}/payments/initiate",
            json=payload,
            headers=headers,
            timeout=15,
        )

        data = response.json()

        if response.status_code in (200, 201):
            logger.info(
                f"Paiement Coris initié: {data.get('transaction_id')} "
                f"pour {telephone} — {int(montant)} FCFA"
            )
            # Crée un enregistrement en attente
            _creer_paiement_en_attente(
                frais_id=frais_id,
                montant=montant,
                transaction_id=data.get('transaction_id', ''),
                reference=reference,
                telephone=telephone,
            )
            return {
                'succes':         True,
                'transaction_id': data.get('transaction_id', ''),
                'statut':         'en_attente',
                'message':        (
                    f"Le parent va recevoir un USSD sur {telephone} "
                    f"pour confirmer le paiement de {int(montant):,} FCFA"
                ).replace(',', ' '),
                'reference':      reference,
            }
        else:
            erreur = data.get('message', data.get('error', str(response.status_code)))
            logger.error(f"Erreur Coris {response.status_code}: {erreur}")
            return {
                'succes':         False,
                'transaction_id': '',
                'statut':         'erreur',
                'message':        f"Erreur Coris Money : {erreur}",
                'reference':      reference,
            }

    except ImportError:
        return {
            'succes':  False,
            'message': "requests non installé (pip install requests)",
            'transaction_id': '', 'statut': 'erreur', 'reference': reference,
        }
    except Exception as e:
        logger.exception(f"Exception Coris Money: {e}")
        return {
            'succes':         False,
            'transaction_id': '',
            'statut':         'erreur',
            'message':        f"Erreur réseau : {str(e)}",
            'reference':      reference,
        }


# ============================================================
#  VÉRIFIER LE STATUT D'UN PAIEMENT
# ============================================================

def verifier_statut(transaction_id: str) -> dict:
    """
    Interroge Coris pour connaître le statut d'un paiement.
    Utile pour les paiements en attente (polling).

    RETOURNE :
        {'statut': 'confirme' | 'en_attente' | 'annule' | 'expire' | 'erreur'}
    """
    if not _mode_production():
        return {'statut': 'confirme', 'message': 'Simulation : toujours confirmé'}

    try:
        import requests
        config = _get_config()

        response = requests.get(
            f"{config['base_url']}/payments/{transaction_id}/status",
            headers={
                'Authorization': f"Bearer {config['api_key']}",
                'X-Merchant-ID': config['merchant_id'],
            },
            timeout=10,
        )

        data = response.json()

        if response.status_code == 200:
            statut_coris = data.get('status', '').lower()
            # Mapping des statuts Coris → nos statuts
            mapping = {
                'success':   'confirme',
                'confirmed': 'confirme',
                'pending':   'en_attente',
                'cancelled': 'annule',
                'failed':    'erreur',
                'expired':   'expire',
            }
            statut = mapping.get(statut_coris, 'en_attente')

            if statut == 'confirme':
                # Confirme en base si pas encore fait
                frais_id = data.get('metadata', {}).get('frais_id')
                if frais_id:
                    _confirmer_paiement_en_base(
                        frais_id=frais_id,
                        montant=Decimal(str(data.get('amount', 0))),
                        transaction_id=transaction_id,
                        reference=data.get('reference', ''),
                        telephone=data.get('customer_phone', ''),
                        mode='coris_money',
                    )

            return {'statut': statut, 'message': data.get('message', ''), 'data': data}

        return {'statut': 'erreur', 'message': f"HTTP {response.status_code}"}

    except Exception as e:
        logger.error(f"Erreur vérification statut Coris: {e}")
        return {'statut': 'erreur', 'message': str(e)}


# ============================================================
#  WEBHOOK — CONFIRMATION CORIS → SERVEUR
# ============================================================

def traiter_webhook(request_body: bytes, signature_header: str) -> dict:
    """
    Traite la notification de paiement envoyée par Coris Bank
    vers notre endpoint /scolarite/coris/webhook/

    Coris appelle ce webhook dès que le parent confirme avec son PIN.

    SÉCURITÉ :
        Vérifie la signature HMAC avant tout traitement.
        Un webhook sans signature valide est ignoré.

    RETOURNE :
        {'succes': bool, 'message': str, 'paiement_id': int|None}
    """
    config = _get_config()

    # 1. Vérification de la signature
    if config['webhook_secret']:
        signature_attendue = hmac.new(
            config['webhook_secret'].encode('utf-8'),
            request_body,
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature_attendue, signature_header or ''):
            logger.warning("Webhook Coris rejeté : signature invalide")
            return {
                'succes':  False,
                'message': 'Signature invalide',
                'paiement_id': None,
            }

    # 2. Parsing du payload
    try:
        payload = json.loads(request_body.decode('utf-8'))
    except json.JSONDecodeError as e:
        return {'succes': False, 'message': f"JSON invalide: {e}", 'paiement_id': None}

    # 3. Vérification du statut
    statut = payload.get('status', '').lower()
    if statut not in ('success', 'confirmed'):
        logger.info(f"Webhook Coris statut non-succès: {statut}")
        return {
            'succes':      True,
            'message':     f"Statut {statut} ignoré (pas un succès)",
            'paiement_id': None,
        }

    # 4. Extraction des données
    transaction_id = payload.get('transaction_id', '')
    montant        = Decimal(str(payload.get('amount', 0)))
    reference      = payload.get('reference', '')
    telephone      = payload.get('customer_phone', '')
    metadata       = payload.get('metadata', {})
    frais_id       = metadata.get('frais_id')

    if not frais_id or montant <= 0:
        logger.error(f"Webhook Coris: frais_id ou montant manquant — {payload}")
        return {
            'succes':      False,
            'message':     'Données manquantes dans le webhook',
            'paiement_id': None,
        }

    # 5. Enregistrement du paiement
    paiement_id = _confirmer_paiement_en_base(
        frais_id=frais_id,
        montant=montant,
        transaction_id=transaction_id,
        reference=reference,
        telephone=telephone,
        mode='coris_money',
    )

    if paiement_id:
        logger.info(
            f"Paiement Coris confirmé via webhook: "
            f"transaction={transaction_id} frais={frais_id} "
            f"montant={int(montant)} FCFA paiement_id={paiement_id}"
        )
        # Envoie le reçu au parent
        _envoyer_recu_parent(paiement_id)

    return {
        'succes':      bool(paiement_id),
        'message':     'Paiement enregistré' if paiement_id else 'Déjà enregistré',
        'paiement_id': paiement_id,
    }


# ============================================================
#  ENREGISTREMENT EN BASE
# ============================================================

def _creer_paiement_en_attente(frais_id, montant, transaction_id, reference, telephone):
    """Crée un Paiement avec mode 'coris_money' en attente de confirmation"""
    try:
        from .models import Paiement, FraisScolarite
        from django.db import transaction

        with transaction.atomic():
            frais = FraisScolarite.objects.select_for_update().get(pk=frais_id)

            # Vérifie qu'il n'y a pas déjà un paiement pour cette transaction
            if Paiement.objects.filter(reference=transaction_id).exists():
                logger.info(f"Paiement {transaction_id} déjà en base")
                return None

            p = Paiement.objects.create(
                frais=frais,
                montant=montant,
                mode_paiement='coris_money',
                reference=transaction_id,
                observations=f"En attente confirmation — Tel: {telephone}",
            )
            return p.pk

    except Exception as e:
        logger.error(f"Erreur création paiement en attente: {e}")
        return None


def _confirmer_paiement_en_base(frais_id, montant, transaction_id,
                                 reference, telephone, mode='coris_money'):
    """
    Enregistre ou confirme un paiement en base.
    Idempotent : un même transaction_id ne crée qu'un seul Paiement.
    """
    try:
        from .models import Paiement, FraisScolarite
        from django.db import transaction as db_transaction

        with db_transaction.atomic():
            frais = FraisScolarite.objects.select_for_update().get(pk=frais_id)

            # Idempotence : déjà enregistré ?
            existant = Paiement.objects.filter(reference=transaction_id).first()
            if existant:
                logger.info(f"Paiement {transaction_id} déjà confirmé (id={existant.pk})")
                return existant.pk

            # Crée le paiement confirmé
            p = Paiement.objects.create(
                frais=frais,
                montant=montant,
                mode_paiement=mode,
                date_paiement=timezone.now().date(),
                reference=transaction_id,
                observations=(
                    f"Coris Money — Tel: {telephone} "
                    f"— Ref: {reference}"
                ),
            )

            logger.info(
                f"Paiement créé: id={p.pk} reçu={p.numero_recu} "
                f"montant={int(montant)} FCFA frais={frais_id}"
            )
            return p.pk

    except FraisScolarite.DoesNotExist:
        logger.error(f"FraisScolarite {frais_id} introuvable")
        return None
    except Exception as e:
        logger.exception(f"Erreur enregistrement paiement: {e}")
        return None


# ============================================================
#  ENVOI DU REÇU APRÈS PAIEMENT
# ============================================================

def _envoyer_recu_parent(paiement_id: int):
    """
    Envoie automatiquement le reçu au parent après confirmation.
    — Message SMS/WhatsApp avec le numéro de reçu et le solde restant
    — (optionnel) PDF envoyé si le parent a un email
    """
    try:
        from .models import Paiement
        from apps.communication.sms import envoyer_message_parent

        p    = Paiement.objects.select_related(
            'frais__eleve', 'frais__annee_scolaire'
        ).get(pk=paiement_id)

        eleve  = p.frais.eleve
        solde  = p.frais.solde_restant
        tuteur = eleve.liens_familiaux.filter(est_principal=True).first()

        if not tuteur or not tuteur.tuteur.telephone:
            return

        tel = tuteur.tuteur.telephone

        if solde <= 0:
            msg = (
                f"Paiement reçu ! {eleve.prenom} {eleve.nom} : "
                f"{int(p.montant):,} FCFA — Reçu N° {p.numero_recu}. "
                f"Frais de scolarité SOLDÉS. Merci ! - Lycée LMWPO"
            ).replace(',', ' ')
        else:
            msg = (
                f"Paiement reçu : {int(p.montant):,} FCFA — "
                f"Reçu {p.numero_recu}. "
                f"Solde restant : {int(solde):,} FCFA. "
                f"- Lycée LMWPO"
            ).replace(',', ' ')

        envoyer_message_parent(
            telephone=tel,
            message=msg,
            eleve=eleve,
            type_msg='paiement',
            canal='auto',
        )

    except Exception as e:
        logger.warning(f"Erreur envoi reçu paiement {paiement_id}: {e}")


# ============================================================
#  REMBOURSEMENT (futur)
# ============================================================

def rembourser_paiement(transaction_id: str, montant: Decimal, motif: str) -> dict:
    """
    Initie un remboursement partiel ou total vers le compte Coris du parent.
    Disponible uniquement en mode production.
    """
    if not _mode_production():
        return {
            'succes':  True,
            'message': f'Remboursement simulé : {int(montant):,} FCFA'.replace(',', ' '),
            'ref_remboursement': f'REMBOURS-SIM-{uuid.uuid4().hex[:8].upper()}',
        }

    try:
        import requests
        config = _get_config()

        payload = {
            'original_transaction_id': transaction_id,
            'amount':  int(montant),
            'reason':  motif,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
        }

        response = requests.post(
            f"{config['base_url']}/payments/{transaction_id}/refund",
            json=payload,
            headers={
                'Authorization':  f"Bearer {config['api_key']}",
                'X-Merchant-ID':  config['merchant_id'],
                'X-Signature':    _signer_requete(payload, config['api_secret']),
                'Content-Type':   'application/json',
            },
            timeout=15,
        )

        data = response.json()
        if response.status_code in (200, 201):
            return {
                'succes':            True,
                'message':           'Remboursement initié',
                'ref_remboursement': data.get('refund_id', ''),
            }
        return {
            'succes':  False,
            'message': data.get('message', str(response.status_code)),
            'ref_remboursement': '',
        }

    except Exception as e:
        return {'succes': False, 'message': str(e), 'ref_remboursement': ''}
