from locust import HttpUser, task, between


class WebsiteUser(HttpUser):
    host = "http://127.0.0.1:8010"

    wait_time = between(1, 3)

    @task(4)
    def home(self):
        self.client.get("/")

    @task(2)
    def products(self):
        self.client.get("/products")

    @task(2)
    def about(self):
        self.client.get("/about")

    @task(1)
    def contact(self):
        self.client.get("/contact")

    @task(1)
    def slow(self):
        self.client.get("/slow")

    @task(1)
    def health(self):
        self.client.get("/health")