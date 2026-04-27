from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import mm
from datetime import datetime

MAX_ROWS_PER_PAGE = 28

class PDFBuilder:

    def __init__(self, output_path):

        self.output_path = output_path

    def generate(self, client, country, items):

        c = canvas.Canvas(self.output_path, pagesize=letter)

        self.draw_header(c, client, country)

        pages = [
            items[i:i+MAX_ROWS_PER_PAGE]
            for i in range(0, len(items), MAX_ROWS_PER_PAGE)
        ]

        for page_index, page_items in enumerate(pages):

            if page_index > 0:
                c.showPage()
                self.draw_header(c, client, country)

            self.draw_table(c, page_items, page_index)

        total = sum([i["total"] for i in items])

        self.draw_total(c, total)

        c.save()

    def draw_header(self, c, client, country):

        date = datetime.today()

        if country == "Colombia":
            date_text = date.strftime("%d de %B de %Y")
        else:
            date_text = date.strftime("%B %d, %Y")

        c.setFont("Helvetica",10)

        c.drawString(50,730,f"Medellin, {date_text}")
        c.drawString(50,700,"Dear Sirs,")
        c.drawString(50,685,client)

    def draw_table(self, c, items, page_index):

        start_y = 620

        c.setFont("Helvetica",9)

        for i,item in enumerate(items):

            y = start_y - (i*18)

            c.drawString(50,y,str(i+1))
            c.drawString(80,y,item["descripcion"])

            model = item["modelo"]
            url = item["url"]

            c.drawString(320,y,model)

            c.linkURL(url,(320,y,380,y+10))

            c.drawString(380,y,str(item["qty"]))
            c.drawString(420,y,f'{item["unit_cost"]:.0f}')
            c.drawString(470,y,f'{item["discount"]}%')
            c.drawString(520,y,f'{item["total"]:.0f}')

    def draw_total(self,c,total):

        c.setFont("Helvetica-Bold",11)

        c.drawString(420,100,"TOTAL:")
        c.drawString(500,100,f"{total:.0f}")