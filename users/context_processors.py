def navigation_context(request):
    return {"is_manager": request.user.has_perm("transactions.archive_transaction")}
