import base64
import getpass
import json
import re
import sys
import warnings
from dataclasses import dataclass
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, quote, unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


AZURE_REF = re.compile(r"\bAB#([1-9][0-9]*)\b", re.IGNORECASE)
JIRA_KEY = r"[A-Z][A-Z0-9]*"
JIRA_REF = re.compile(rf"\b({JIRA_KEY}-[1-9][0-9]*)\b")
URL = re.compile(r"https?://[^\s<>\])]+")
QUERY_ID = re.compile(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", re.IGNORECASE)
AZURE_FIELDS = ("System.Title", "System.WorkItemType", "System.State")
JIRA_FIELDS = ("summary", "issuetype", "status")


@dataclass(frozen=True)
class Scope:
    provider: str
    base: str
    kind: str
    value: str = ""

    def references(self, message):
        pattern = AZURE_REF if self.provider == "azure" else JIRA_REF
        keys = pattern.findall(URL.sub(" ", message))
        for url in URL.findall(message):
            try:
                linked = parse_scope(url.rstrip(".,;"))
            except ValueError:
                continue
            if linked.kind == "item" and linked.base.casefold() == self.base.casefold():
                keys.append(linked.value)
        return list(dict.fromkeys(keys))


def parse_scope(url):
    link = urlsplit(url)
    if (
        link.scheme != "https"
        or link.netloc != link.hostname
        or not link.hostname
        or link.username is not None
        or any(ord(char) < 32 for char in url)
    ):
        raise ValueError("Use an HTTPS work item URL without credentials or a custom port.")
    parts = [unquote(part) for part in link.path.strip("/").split("/")]
    if any(not part or part in {".", ".."} or "/" in part or "\\" in part for part in parts):
        raise ValueError("Unsupported work item URL path.")
    if link.hostname == "dev.azure.com" and len(parts) >= 2:
        org, project, *rest = parts
        base = f"https://dev.azure.com/{quote(org, safe='')}/{quote(project, safe='')}"
        if not rest:
            return Scope("azure", base, "project")
        if len(rest) == 3 and rest[:2] == ["_workitems", "edit"]:
            if re.fullmatch(r"[1-9][0-9]*", rest[2]):
                return Scope("azure", base, "item", rest[2])
        if len(rest) == 3 and rest[0] == "_queries" and rest[1] in {"query", "query-edit"}:
            if QUERY_ID.fullmatch(rest[2]):
                return Scope("azure", base, "query", rest[2])
    elif re.fullmatch(r"[a-z0-9][a-z0-9-]*\.atlassian\.net", link.hostname):
        base = f"https://{link.hostname}"
        if len(parts) == 2 and parts[0] == "browse":
            if JIRA_REF.fullmatch(parts[1]):
                return Scope("jira", base, "item", parts[1])
            if re.fullmatch(JIRA_KEY, parts[1]):
                return Scope("jira", base, "project", parts[1])
        if len(parts) >= 4 and parts[0] == "jira" and parts[2] == "projects":
            if re.fullmatch(JIRA_KEY, parts[3]):
                return Scope("jira", base, "project", parts[3])
        if parts == ["issues"]:
            params = parse_qs(link.query)
            jql, *extra = params.get("jql", [""])
            if jql.strip() and not extra:
                return Scope("jira", base, "query", jql)
            if "jql" not in params:
                filter_id, *extra = params.get("filter", [""])
                if not extra and re.fullmatch(r"[1-9][0-9]*", filter_id):
                    return Scope("jira", base, "query", f"filter = {filter_id}")
    raise ValueError("Use a supported Azure DevOps Services or Jira Cloud item, project or query URL.")


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class HTTPStatus(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(f"Work item API returned HTTP {code}; check access, the URL, or rate limits.")


class WorkItems:
    def __init__(self, scope, account, token):
        self.scope = scope
        self.opener = build_opener(NoRedirect())
        encoded = base64.b64encode(f"{account}:{token}".encode("utf-8")).decode("ascii")
        self.headers = {"Authorization": f"Basic {encoded}", "Accept": "application/json"}

    @classmethod
    def prompt(cls, scope):
        if not sys.stdin.isatty():
            raise RuntimeError("Run the collector in your own interactive terminal to enter a token.")
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error", getpass.GetPassWarning)
                account = getpass.getpass("Jira account email (hidden): ").strip() if scope.provider == "jira" else ""
                token = getpass.getpass("Read-only work item API token (hidden): ").strip()
        except (EOFError, getpass.GetPassWarning):
            raise RuntimeError("No secure terminal input is available; no credentials were accepted.") from None
        if not token or (scope.provider == "jira" and not account):
            raise ValueError("The required work item credentials were not supplied.")
        return cls(scope, account, token)

    def get(self, path, **params):
        request = Request(f"{self.scope.base}{path}?{urlencode(params)}", headers=self.headers)
        try:
            with self.opener.open(request, timeout=20) as response:
                raw = response.read(2_000_001)
        except HTTPError as error:
            code = error.code
            error.close()
            raise HTTPStatus(code) from None
        except (URLError, TimeoutError):
            raise RuntimeError("Could not reach the work item service securely.") from None
        if len(raw) > 2_000_000:
            raise ValueError("Work item API response exceeded the safety limit; narrow the scope.")
        try:
            data = json.loads(raw)
        except (ValueError, UnicodeError):
            raise ValueError("Work item API did not return valid JSON.") from None
        if not isinstance(data, dict):
            raise ValueError("Work item API returned an unexpected response.")
        return data

    def query_keys(self, references):
        if self.scope.provider == "azure":
            data = self.get(f"/_apis/wit/wiql/{self.scope.value}", **{"$top": 1001, "api-version": "7.1"})
            if data.get("queryType") != "flat":
                raise ValueError("Only flat Azure DevOps saved queries are supported.")
            if len(data["workItems"]) > 1000:
                raise ValueError("The Azure DevOps query exceeds 1,000 items; narrow it and retry.")
            return {str(item["id"]) for item in data["workItems"]} & references

        keys = set()
        seen = set()
        params = {"jql": self.scope.value, "maxResults": 100, "fields": "summary"}
        for _ in range(20):
            data = self.get("/rest/api/3/search/jql", **params)
            keys.update(item["key"] for item in data["issues"] if item["key"] in references)
            if keys == references or data.get("isLast") is True:
                return keys
            next_page = data.get("nextPageToken")
            if not next_page and data.get("isLast") is not False:
                return keys
            if not next_page or next_page in seen:
                raise ValueError("Jira returned an invalid search page token.")
            seen.add(next_page)
            params["nextPageToken"] = next_page
        raise ValueError("The Jira query exceeds 20 pages; narrow it and retry.")

    def item(self, key):
        try:
            if self.scope.provider == "azure":
                fields_to_fetch = ",".join((*AZURE_FIELDS, "System.TeamProject"))
                data = self.get(f"/_apis/wit/workitems/{key}", **{"fields": fields_to_fetch, "api-version": "7.1"})
                if str(data["id"]) != key:
                    raise ValueError("Azure DevOps returned a different work item ID.")
                fields = data["fields"]
                project = unquote(self.scope.base.rsplit("/", 1)[-1])
                if fields["System.TeamProject"].casefold() != project.casefold():
                    return {"key": key, "status": "outside_scope"}
                title, kind, state = (fields[field] for field in AZURE_FIELDS)
            else:
                data = self.get(f"/rest/api/3/issue/{key}", fields=",".join(JIRA_FIELDS))
                if data["key"] != key:
                    raise ValueError("Jira returned a different issue key; use its current key.")
                fields = data["fields"]
                title, kind, state = fields["summary"], fields["issuetype"]["name"], fields["status"]["name"]
        except HTTPStatus as error:
            if error.code not in {403, 404}:
                raise
            return {"key": key, "status": "not_found_or_inaccessible"}
        return {"key": key, "status": "retrieved", "title": title, "type": kind, "state": state}
