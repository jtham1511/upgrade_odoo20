# Re-sync sale_order.unrevisioned_name with name for original (non-revised)
# orders that were renamed after creation. A stale unrevisioned_name makes the
# sale_order_revision constraint unique(unrevisioned_name, revision_number,
# company_id) fail when the sequence hands out that number again.


def migrate(cr, version):
    cr.execute(
        """
        SELECT 1 FROM information_schema.columns
         WHERE table_name = 'sale_order' AND column_name = 'unrevisioned_name'
        """
    )
    if not cr.fetchone():
        return
    cr.execute(
        """
        UPDATE sale_order so
           SET unrevisioned_name = so.name
         WHERE COALESCE(so.revision_number, 0) = 0
           AND so.unrevisioned_name IS DISTINCT FROM so.name
           AND NOT EXISTS (
                SELECT 1 FROM sale_order o
                 WHERE o.id != so.id
                   AND o.company_id = so.company_id
                   AND o.unrevisioned_name = so.name
                   AND COALESCE(o.revision_number, 0) = 0
           )
        """
    )
