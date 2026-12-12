"""Hosted entry point: Rob Santa at /, North Pole Heist at /heist, one passcode for both."""
import heist
import rob_santa


class Handler(rob_santa.Handler):
    def do_GET(self):
        if self.path == "/heist":
            self.send(200, heist.PAGE.read_bytes(), "text/html")
        elif self.path == "/api/mode":
            self.send(200, {"demo": not self.is_live(), "needs_code": bool(self.access_code) and not self.demo})
        else:
            super().do_GET()

    def do_POST(self):
        if self.path == "/api/heist":
            return heist.run_heist(self)
        super().do_POST()


rob_santa.Handler = Handler  # main() configures and serves this class
rob_santa.main()
