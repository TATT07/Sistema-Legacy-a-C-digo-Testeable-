class EmailService:
    def send(self, to: str, subject: str, body: str) -> None:
        raise NotImplementedError

class SmtpEmailService(EmailService):
    def send(self, to: str, subject: str, body: str) -> None:
        print(f"Sending email to {to}: {subject}\n{body}")

class MockEmailService(EmailService):
    def __init__(self):
        self.sent = []  
    def send(self, to: str, subject: str, body: str) -> None:
        self.sent.append((to, subject, body))
