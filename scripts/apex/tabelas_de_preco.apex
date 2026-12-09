// Tabelas de preço da NovaTech: a padrão (base obrigatória) e a "NovaTech 2026", que as oportunidades usam.
// Preço mensal de lista do catálogo do gerador v1.1.1 (products.csv). Idempotente: rodar de novo só confere.
Map<String, Decimal> lista = new Map<String, Decimal>{
    'PRD-000001' => 490, 'PRD-000002' => 1290, 'PRD-000003' => 3900, 'PRD-000004' => 690,
    'PRD-000005' => 890, 'PRD-000006' => 750, 'PRD-000007' => 420, 'PRD-000008' => 550 };

Pricebook2 padrao = [SELECT Id, IsActive FROM Pricebook2 WHERE IsStandard = true LIMIT 1];
if (!padrao.IsActive) { padrao.IsActive = true; update padrao; }

List<Pricebook2> nt = [SELECT Id FROM Pricebook2 WHERE Name = 'NovaTech 2026' LIMIT 1];
Pricebook2 novatech = nt.isEmpty() ? new Pricebook2(Name = 'NovaTech 2026',
    Description = 'Preço de lista mensal; desconto acima de 15% passa por aprovação (projeto 30).', IsActive = true) : nt[0];
upsert novatech;

Map<String, Product2> prod = new Map<String, Product2>();
for (Product2 p : [SELECT Id, ProductCode FROM Product2 WHERE ProductCode IN :lista.keySet()]) { prod.put(p.ProductCode, p); }

Set<String> existe = new Set<String>();
for (PricebookEntry e : [SELECT Pricebook2Id, Product2.ProductCode FROM PricebookEntry
                         WHERE Product2.ProductCode IN :lista.keySet() AND Pricebook2Id IN (:padrao.Id, :novatech.Id)]) {
    existe.add(e.Pricebook2Id + '|' + e.Product2.ProductCode);
}
List<PricebookEntry> novos = new List<PricebookEntry>();
for (Id pb : new List<Id>{ padrao.Id, novatech.Id }) {   // a padrão antes: a outra exige a entrada padrão
    for (String c : lista.keySet()) {
        if (!existe.contains(pb + '|' + c)) {
            novos.add(new PricebookEntry(Pricebook2Id = pb, Product2Id = prod.get(c).Id, UnitPrice = lista.get(c), IsActive = true));
        }
    }
}
insert novos;
System.debug(LoggingLevel.ERROR, 'TABELAS produtos=' + prod.size() + ' entradas_novas=' + novos.size()
    + ' total=' + [SELECT COUNT() FROM PricebookEntry WHERE Product2.ProductCode IN :lista.keySet()]);
