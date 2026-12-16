class DataMixin:
    title_page = ""
    paginate_by = 5

    def get_title(self):
        return self.title_page

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["title"] = self.get_title()
        return context
