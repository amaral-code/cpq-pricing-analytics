"""Cotações das oportunidades em aberto na org, com os itens e descontos reais do gerador."""
import json
import shutil
import subprocess
from pathlib import Path

from . import dados as D

SF = shutil.which("sf") or "sf"
PASTA = Path(__file__).resolve().parent.parent / "saida" / "crm"

APEX = r"""
// gerado por python -m cpq crm: cria uma cotação por oportunidade em aberto que ainda não tem, com os itens reais
List<Object> dados = (List<Object>) JSON.deserializeUntyped(JSON_DADOS);
Pricebook2 pb = [SELECT Id FROM Pricebook2 WHERE Name = 'NovaTech 2026' LIMIT 1];
Map<String, PricebookEntry> pbe = new Map<String, PricebookEntry>();
for (PricebookEntry e : [SELECT Id, Product2Id, Product2.ProductCode, UnitPrice FROM PricebookEntry WHERE Pricebook2Id = :pb.Id]) {
    pbe.put(e.Product2.ProductCode, e);
}
Set<String> ids = new Set<String>();
for (Object o : dados) { ids.add((String) ((Map<String, Object>) o).get('opp')); }
Map<String, Opportunity> opps = new Map<String, Opportunity>();
for (Opportunity o : [SELECT Id, ID_NovaTech__c, (SELECT Id FROM Quotes) FROM Opportunity
                      WHERE ID_NovaTech__c IN :ids AND IsClosed = false]) {
    opps.put(o.ID_NovaTech__c, o);
}
List<Quote> qs = new List<Quote>();
List<Map<String, Object>> fila = new List<Map<String, Object>>();
for (Object x : dados) {
    Map<String, Object> d = (Map<String, Object>) x;
    Opportunity o = opps.get((String) d.get('opp'));
    if (o == null || !o.Quotes.isEmpty()) { continue; }
    qs.add(new Quote(Name = 'Cotação ' + d.get('opp'), OpportunityId = o.Id, Pricebook2Id = pb.Id, Status = 'Rascunho'));
    fila.add(d);
}
insert qs;
List<QuoteLineItem> itens = new List<QuoteLineItem>();
for (Integer i = 0; i < qs.size(); i++) {
    for (Object y : (List<Object>) fila[i].get('itens')) {
        Map<String, Object> it = (Map<String, Object>) y;
        PricebookEntry e = pbe.get((String) it.get('produto'));
        itens.add(new QuoteLineItem(QuoteId = qs[i].Id, PricebookEntryId = e.Id, Product2Id = e.Product2Id,
            Quantity = 12, UnitPrice = e.UnitPrice, Discount = (Decimal) it.get('desconto')));
    }
}
insert itens;
System.debug(LoggingLevel.ERROR, 'CARGA abertas_na_org=' + opps.size() + ' cotacoes_novas=' + qs.size() + ' itens_novos=' + itens.size());
"""


def dados() -> list[dict]:
    """Oportunidades em aberto no gerador, com produto e desconto em % (o Salesforce guarda 15, não 0,15)."""
    b = D.base()
    o = b["opportunities"]
    abertas = o[~o["stage"].isin(D.FECHADAS)]["opportunity_id"]
    i = D.itens(b)
    i = i[i["opportunity_id"].isin(abertas)]
    return [{"opp": k, "itens": [{"produto": p, "desconto": round(float(d) * 100, 2)}
                                 for p, d in zip(g["product_id"], g["discount"])]}
            for k, g in i.groupby("opportunity_id")]


def carregar(org: str = "novatech") -> str:
    PASTA.mkdir(parents=True, exist_ok=True)
    texto = json.dumps(dados(), ensure_ascii=False)
    literal = texto.replace("\\", "\\\\").replace("'", "\\'")   # o JSON vira string Apex entre aspas simples
    (PASTA / "carga.apex").write_text(f"String JSON_DADOS = '{literal}';\n" + APEX, encoding="utf-8")
    r = subprocess.run([SF, "apex", "run", "--file", "carga.apex", "--target-org", org], cwd=PASTA,
                       capture_output=True, text=True, encoding="utf-8", check=False)
    # a última linha com CARGA é a do resultado; a primeira é o eco do código no log
    linhas = [linha[linha.index("CARGA"):] for linha in r.stdout.splitlines() if "CARGA abertas_na_org=" in linha]
    return linhas[-1] if linhas else r.stdout[-2000:] + r.stderr[-2000:]
