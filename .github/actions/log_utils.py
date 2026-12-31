import os
import logging

IS_GITHUB_ACTIONS = os.environ.get("GITHUB_ACTIONS") == "true"


class _ColorFormatter(logging.Formatter):
    LEVEL_COLORS = {
        logging.DEBUG:   "\033[90m",       # grey
        logging.INFO:    "\033[32m",       # green
        logging.WARNING: "\033[33;1m",     # yellow bold
        logging.ERROR:   "\033[31;1m",     # red bold
    }
    MSG_COLORS = {
        logging.DEBUG:   "\033[90m",       # grey
        logging.INFO:    "",               # default white — easiest to read
        logging.WARNING: "\033[33m",       # yellow
        logging.ERROR:   "\033[31m",       # red
    }
    RESET = "\033[0m"
    DIM   = "\033[2m"

    def format(self, record):
        lc = self.LEVEL_COLORS.get(record.levelno, "")
        mc = self.MSG_COLORS.get(record.levelno, "")
        ts = self.formatTime(record, self.datefmt)
        level = record.levelname
        msg = record.getMessage()
        return f"{self.DIM}{ts}{self.RESET} - {lc}{level}{self.RESET} - {mc}{msg}{self.RESET}"


def setup_logging():
    _handler = logging.StreamHandler()
    _handler.setFormatter(
        _ColorFormatter(datefmt='%B %d, %Y %I:%M %p') if IS_GITHUB_ACTIONS
        else logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%B %d, %Y %I:%M %p')
    )
    logging.basicConfig(level=logging.INFO, handlers=[_handler])


def gh_group(title):
    if IS_GITHUB_ACTIONS:
        print(f"::group::{title}", flush=True)


def gh_endgroup():
    if IS_GITHUB_ACTIONS:
        print("::endgroup::", flush=True)


def gh_warning(msg):
    if IS_GITHUB_ACTIONS:
        print(f"::warning::{msg}", flush=True)
    logging.warning(msg)


def gh_error(msg):
    if IS_GITHUB_ACTIONS:
        print(f"::error::{msg}", flush=True)
    logging.error(msg)
