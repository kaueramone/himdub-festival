"""Reviewed public instructions; no customer or ticket data is included."""
COPY = {
 'pt':{
  'title':'Como trocar o titular do bilhete','intro':'Passa o teu bilhete para outra pessoa, com confirmação por email e um novo QR. A troca só termina depois de o pagamento da taxa ser confirmado.',
  'account':'Entrar na minha conta','pdf':'Descarregar o guia em PDF (português)','steps':[
   ('Entra na tua conta','Usa o email que recebe o bilhete. Pede o link de acesso, abre o email e confirma a entrada. Não precisas de uma palavra-passe. Na primeira entrada, escolhe o idioma das comunicações.'),
   ('Escolhe o bilhete','Abre «Bilhetes» e, no bilhete que queres transferir, selecciona «Pedir alteração / ajuda».'),
   ('Pede o link privado','Na secção «Transferir para outra pessoa», consulta a taxa e pede o link privado de transferência. Abre o email «Confirmar troca de titular» e continua com a mesma conta.'),
   ('Indica o novo titular','Preenche o nome completo e o email da pessoa que vai receber o bilhete. Confirma os dados e as condições antes de avançar para o pagamento.'),
   ('Paga a taxa na Teya','Confirma o valor apresentado e conclui o pagamento no checkout seguro. Aguarda a verificação: regressar ao website ainda não significa que o pagamento esteja confirmado.'),
   ('Guarda o novo bilhete','Após confirmação, o QR antigo é invalidado. O novo titular recebe o novo bilhete no email indicado; o titular anterior recebe a confirmação da troca.')],
  'conditions':'Antes de começar','conditions_text':'O bilhete tem de estar pago, sem check-in e sem cancelamento. A taxa e a data-limite são as indicadas no website. Para Family Ticket e Accessibility Pass, contacta a organização.',
  'help':'Dúvidas ou correcção de nome?','help_text':'Uma correcção simples pode ser pedida à organização na página de alterações do bilhete. Não é uma troca automática. Se o pagamento estiver pendente, consulta o mesmo link antes de repetir. Este serviço não inclui a revenda nem o pagamento do preço do bilhete entre pessoas.',
  'minors_title':'Crianças, famílias e acessibilidade','minors_text':'Quando aplicável, descarrega a autorização para menores. Consulta no próprio documento as situações em que é necessária; imprime, preenche, assina e traz no dia do festival. Não envies documentos de identificação por este website.',
  'minors_download':'Descarregar autorização para menores (PDF · PT/EN)','guide_link':'Troca de titular: passo a passo','photo':'Fotografias','external':'Abrir galeria do fotógrafo','gallery_intro':'As memórias do festival, pelo olhar de quem as fotografou. Escolhe uma capa para visitar a galeria original do fotógrafo.','demo':'Imagem de demonstração: nomes e bilhetes fictícios.'},
 'en':{
  'title':'How to change the ticket holder','intro':'Pass your ticket to another person with email confirmation and a new QR code. The change only completes once payment of the fee is confirmed.',
  'account':'Open my account','pdf':'Download the PDF guide (Portuguese)','steps':[
   ('Sign in to your account','Use the email address that receives the ticket. Request an access link, open the email and confirm sign-in. No password is needed. On your first visit, choose your communication language.'),
   ('Choose the ticket','Open “Bilhetes” and select “Pedir alteração / ajuda” on the ticket you want to transfer.'),
   ('Request the private link','Under “Transferir para outra pessoa”, check the fee and request the private transfer link. Open the confirmation email and continue using the same account.'),
   ('Enter the new holder’s details','Enter the full name and email address of the person receiving the ticket. Check the details and conditions before continuing to payment.'),
   ('Pay the fee with Teya','Check the amount shown and complete payment in the secure checkout. Wait for verification: returning to the website does not itself confirm payment.'),
   ('Keep the new ticket','Once confirmed, the old QR code is invalidated. The new holder receives the new ticket at the email address provided; the previous holder receives confirmation of the change.')],
  'conditions':'Before you start','conditions_text':'The ticket must be paid, unused and not cancelled. The applicable fee and deadline are shown on the website. For Family Ticket and Accessibility Pass, contact the organisers.',
  'help':'Questions or a name correction?','help_text':'A simple correction can be requested from the organisers on the ticket’s changes page. This is not an automatic transfer. If payment is pending, check the same link before trying again. This service does not include ticket resale or payment of the ticket price between people.',
  'minors_title':'Children, families and accessibility','minors_text':'Where applicable, download the authorisation for minors. Check the document for the situations in which it is required; print it, fill it in, sign it and bring it to the festival. Do not send identity documents through this website.',
  'minors_download':'Download authorisation for minors (PDF · PT/EN)','guide_link':'Ticket holder change: step by step','photo':'Photography','external':'Open the photographer’s gallery','gallery_intro':'Festival memories through the eyes of the photographers. Choose a cover to visit the photographer’s original gallery.','demo':'Demonstration image: fictional names and tickets.'},
 'fr':{
  'title':'Comment changer le titulaire du billet','intro':'Transmets ton billet à une autre personne avec confirmation par email et un nouveau QR. Le changement est finalisé uniquement après confirmation du paiement des frais.',
  'account':'Ouvrir mon compte','pdf':'Télécharger le guide PDF (portugais)','steps':[
   ('Connecte-toi à ton compte','Utilise l’adresse email qui reçoit le billet. Demande un lien d’accès, ouvre l’email et confirme la connexion. Aucun mot de passe n’est nécessaire. À la première connexion, choisis la langue des communications.'),
   ('Choisis le billet','Ouvre « Bilhetes » et sélectionne « Pedir alteração / ajuda » sur le billet à transmettre.'),
   ('Demande le lien privé','Dans « Transferir para outra pessoa », consulte les frais et demande le lien privé. Ouvre l’email de confirmation et continue avec le même compte.'),
   ('Indique le nouveau titulaire','Saisis le nom complet et l’email de la personne qui recevra le billet. Vérifie les coordonnées et les conditions avant de passer au paiement.'),
   ('Paie les frais avec Teya','Vérifie le montant et termine le paiement sur la page sécurisée. Attends la vérification : revenir sur le site ne confirme pas à lui seul le paiement.'),
   ('Garde le nouveau billet','Après confirmation, l’ancien QR est invalidé. Le nouveau titulaire reçoit son billet à l’adresse indiquée ; l’ancien titulaire reçoit la confirmation du changement.')],
  'conditions':'Avant de commencer','conditions_text':'Le billet doit être payé, non utilisé et non annulé. Les frais et la date limite applicables sont indiqués sur le site. Pour Family Ticket et Accessibility Pass, contacte l’organisation.',
  'help':'Une question ou une correction de nom ?','help_text':'Une simple correction peut être demandée à l’organisation depuis la page de modifications du billet. Ce n’est pas un transfert automatique. Si le paiement est en attente, consulte le même lien avant de réessayer. Ce service ne comprend ni revente ni paiement du prix du billet entre personnes.',
  'minors_title':'Enfants, familles et accessibilité','minors_text':'Si nécessaire, télécharge l’autorisation pour mineurs. Consulte les situations concernées dans le document ; imprime-le, remplis-le, signe-le et apporte-le au festival. N’envoie pas de documents d’identité par ce site.',
  'minors_download':'Télécharger l’autorisation pour mineurs (PDF · PT/EN)','guide_link':'Changement de titulaire : étape par étape','photo':'Photographies','external':'Ouvrir la galerie du photographe','gallery_intro':'Les souvenirs du festival à travers le regard des photographes. Choisis une couverture pour visiter la galerie originale du photographe.','demo':'Image de démonstration : noms et billets fictifs.'},
 'es':{
  'title':'Cómo cambiar el titular de la entrada','intro':'Pasa tu entrada a otra persona con confirmación por email y un nuevo QR. El cambio solo se completa cuando se confirma el pago de la tarifa.',
  'account':'Entrar en mi cuenta','pdf':'Descargar la guía en PDF (portugués)','steps':[
   ('Entra en tu cuenta','Usa el email que recibe la entrada. Solicita un enlace de acceso, abre el email y confirma la entrada en tu cuenta. No necesitas contraseña. La primera vez, elige el idioma de las comunicaciones.'),
   ('Elige la entrada','Abre «Bilhetes» y selecciona «Pedir alteração / ajuda» en la entrada que quieras transferir.'),
   ('Solicita el enlace privado','En «Transferir para outra pessoa», consulta la tarifa y solicita el enlace privado. Abre el email de confirmación y continúa con la misma cuenta.'),
   ('Indica el nuevo titular','Escribe el nombre completo y el email de quien recibirá la entrada. Revisa los datos y las condiciones antes de pasar al pago.'),
   ('Paga la tarifa con Teya','Confirma el importe y completa el pago en la página segura. Espera la verificación: volver al sitio web no confirma por sí solo el pago.'),
   ('Guarda la nueva entrada','Tras la confirmación, el QR anterior se invalida. El nuevo titular recibe la nueva entrada en el email indicado; el titular anterior recibe la confirmación del cambio.')],
  'conditions':'Antes de empezar','conditions_text':'La entrada debe estar pagada, sin registro de entrada y sin cancelar. La tarifa y la fecha límite aplicables aparecen en el sitio web. Para Family Ticket y Accessibility Pass, contacta con la organización.',
  'help':'¿Dudas o una corrección de nombre?','help_text':'Puedes solicitar una corrección sencilla a la organización desde la página de cambios de la entrada. No es una transferencia automática. Si el pago está pendiente, consulta el mismo enlace antes de repetirlo. Este servicio no incluye la reventa ni el pago del precio de la entrada entre personas.',
  'minors_title':'Menores, familias y accesibilidad','minors_text':'Cuando corresponda, descarga la autorización para menores. Consulta en el documento en qué situaciones es necesaria; imprímela, rellénala, fírmala y llévala al festival. No envíes documentos de identidad a través de este sitio web.',
  'minors_download':'Descargar autorización para menores (PDF · PT/EN)','guide_link':'Cambio de titular: paso a paso','photo':'Fotografías','external':'Abrir galería del fotógrafo','gallery_intro':'Los recuerdos del festival a través de los ojos de sus fotógrafos. Elige una portada para visitar la galería original del fotógrafo.','demo':'Imagen de demostración: nombres y entradas ficticios.'},
}

def guide_copy():
    from i18n import current_lang
    return COPY.get(current_lang(),COPY['en'])
