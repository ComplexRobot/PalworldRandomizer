# The app whose page reports to its server and carries out its orders, for the checks of the browser app that put
# contents into a page.
from browsers.ordered_page_contents import OrderedPageContents
from browsers.page_orders import PageOrders
from browsers.page_reports import PageReports
from browsers.publication_server import PUBLICATION
from browsers.reporting_server import REPORT_SCRIPTS, reporting_server
from driver.clock import Clock


# A reporting_server, started, and the contents that a check brings into its page, of which only one may be open.
class ReportedApp:
    # Starts the server.
    def __init__(self):
        orders = PageOrders()
        reports = PageReports()
        self.server = reporting_server(PUBLICATION, REPORT_SCRIPTS, reports, orders)
        self.contents = OrderedPageContents(orders, reports, Clock())
