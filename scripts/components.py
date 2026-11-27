"""Small shared presentation components; all assets are served locally."""
from html import escape
from urllib.parse import quote

def paragraphs(text, formatter=escape):
    return ''.join('<p>'+formatter(part)+'</p>' for part in text.split('\n\n') if part.strip())

def platform_links(links):
    platforms=(('spotify','spotify','Spotify','ספוטיפיי'),('apple','applepodcasts','Apple Podcasts','אפל פודקאסטים'),('youtube','youtube','YouTube','יוטיוב'))
    return ''.join(
        '<a href="'+escape(links[key],quote=True)+'"><span class="platform-name">'
        '<img class="platform-icon" src="icons/'+icon+'.svg" width="28" height="28" alt="" aria-hidden="true">'
        '<span lang="en" dir="ltr">'+english+'</span></span><span>'+hebrew+'</span></a>'
        for key,icon,english,hebrew in platforms
    )

def tiktok_link(links):
    return ('<a class="button button-brown tiktok-button" href="'+escape(links['tiktok'],quote=True)+'">'
            '<img src="icons/tiktok.svg" width="24" height="24" alt="" aria-hidden="true">'
            '<span>לצפייה בטיקטוק</span></a>')

def contact_section(links, content, base, inner=False):
    email = escape(links['email'], quote=True)
    action = 'https://formsubmit.co/' + quote(links['email'], safe='@')
    return (
        '<section id="contact" class="contact'+(' contact-on-page' if inner else '')+'" aria-labelledby="contact-title">'
        '<div class="'+('' if inner else 'container ')+'contact-inner">'
        '<div class="contact-intro"><h2 id="contact-title">'+escape(content['heading'])+'</h2>'
        '<p>'+escape(content['intro'])+'</p></div>'
        '<div class="contact-fields"><form class="contact-form" action="'+escape(action,quote=True)+'" method="POST" accept-charset="UTF-8">'
        '<input type="hidden" name="_subject" value="'+escape(content['email_subject'],quote=True)+'">'
        '<input type="hidden" name="_template" value="table">'
        '<input type="hidden" name="_captcha" value="false">'
        '<input type="hidden" name="_next" value="'+escape(base+'thanks.html',quote=True)+'">'
        '<div class="form-honey" aria-hidden="true"><label for="contact-website">Website</label>'
        '<input id="contact-website" type="text" name="_honey" tabindex="-1" autocomplete="off"></div>'
        '<div class="form-row"><div class="form-field"><label for="contact-name">שם מלא <span>(חובה)</span></label>'
        '<input id="contact-name" name="name" autocomplete="name" required maxlength="120"></div>'
        '<div class="form-field"><label for="contact-email">כתובת מייל <span>(חובה)</span></label>'
        '<input id="contact-email" name="email" type="email" dir="ltr" autocomplete="email" required maxlength="254"></div></div>'
        '<div class="form-field"><label for="contact-phone">טלפון <span>(לא חובה)</span></label>'
        '<input id="contact-phone" name="phone" type="tel" dir="ltr" autocomplete="tel" maxlength="40"></div>'
        '<div class="form-field"><label for="contact-message">במה אפשר לעזור? <span>(חובה)</span></label>'
        '<textarea id="contact-message" name="message" rows="5" required maxlength="5000"></textarea></div>'
        '<button class="button button-brown" type="submit">'+escape(content['submit_label'])+'</button>'
        '<p class="form-privacy">הפרטים נשלחים אליי דרך <a href="https://formsubmit.co/privacy.pdf" lang="en" dir="ltr">FormSubmit</a>.</p>'
        '<p class="form-status" role="status" hidden></p>'
        '</form><p class="contact-direct">'+escape(content['direct_email_label'])+'<br>'
        '<a href="mailto:'+email+'" dir="ltr">'+email+'</a></p></div></div></section>'
    )
