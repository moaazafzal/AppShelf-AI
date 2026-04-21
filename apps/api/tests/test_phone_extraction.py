from app.utils.phones import extract_contacts_from_html


def test_extracts_tel_link_phone():
    html = '<html><body><a href="tel:+1 (202) 555-0111">Call</a></body></html>'
    contacts = extract_contacts_from_html(html)
    assert contacts.phone == "+12025550111"
    assert contacts.phone_raw == "+1 (202) 555-0111"


def test_extracts_regex_phone_and_email():
    html = """
    <html>
      <body>
        <p>Support: support@example.com</p>
        <p>Phone: +44 20 7946 0018</p>
      </body>
    </html>
    """
    contacts = extract_contacts_from_html(html)
    assert contacts.email == "support@example.com"
    assert contacts.phone == "+442079460018"

