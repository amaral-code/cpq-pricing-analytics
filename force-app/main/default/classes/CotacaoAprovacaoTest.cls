/**
 * O processo de cotação na org, de ponta a ponta: o Flow envia sozinho acima de 15%, a regra barra
 * apresentar sem aprovação, a aprovação libera, e subir o desconto depois barra de novo.
 * Não há classe Apex de produção neste projeto: o teste prova a configuração (Flow, aprovação e regra).
 */
@IsTest
private class CotacaoAprovacaoTest {
    @TestSetup
    static void dados() {
        // a org aplica permissão de campo até na consulta de teste: quem testa precisa ler os 2 campos
        Id ps = [SELECT Id FROM PermissionSet WHERE Name = 'NovaTech_Cotacao'].Id;
        if ([SELECT COUNT() FROM PermissionSetAssignment WHERE AssigneeId = :UserInfo.getUserId() AND PermissionSetId = :ps] == 0) {
            System.runAs(new User(Id = UserInfo.getUserId())) {
                insert new PermissionSetAssignment(AssigneeId = UserInfo.getUserId(), PermissionSetId = ps);
            }
        }
        Product2 p = new Product2(Name = 'NovaCRM Pro (teste)', ProductCode = 'TESTE-PRO', IsActive = true);
        insert p;
        insert new PricebookEntry(Pricebook2Id = Test.getStandardPricebookId(), Product2Id = p.Id, UnitPrice = 1290, IsActive = true);
        Account a = new Account(Name = 'NovaTech Teste Cotação');
        insert a;
        Opportunity o = new Opportunity(Name = 'Teste cotação', AccountId = a.Id, CloseDate = Date.today().addDays(30),
            StageName = [SELECT ApiName FROM OpportunityStage WHERE IsActive = true AND IsClosed = false ORDER BY SortOrder LIMIT 1].ApiName,
            Pricebook2Id = Test.getStandardPricebookId());
        insert o;
    }

    private static Quote cotacao(Decimal desconto) {
        Opportunity o = [SELECT Id FROM Opportunity LIMIT 1];
        PricebookEntry e = [SELECT Id, Product2Id FROM PricebookEntry WHERE Product2.ProductCode = 'TESTE-PRO' LIMIT 1];
        Quote q = new Quote(Name = 'Cotação ' + desconto + '%', OpportunityId = o.Id, Pricebook2Id = Test.getStandardPricebookId(), Status = 'Rascunho');
        insert q;
        insert new QuoteLineItem(QuoteId = q.Id, PricebookEntryId = e.Id, Product2Id = e.Product2Id, Quantity = 12,
            UnitPrice = 1290, Discount = desconto);
        return q;
    }

    private static Quote ler(Id id) {
        return [SELECT Status, Desconto_Maximo__c, Desconto_Aprovado_Ate__c FROM Quote WHERE Id = :id];
    }

    private static Integer pendentes(Id id) {
        return [SELECT COUNT() FROM ProcessInstance WHERE TargetObjectId = :id AND Status = 'Pending'];
    }

    private static String apresentar(Id id) {
        Database.SaveResult r = Database.update(new Quote(Id = id, Status = 'Apresentado'), false);
        return r.isSuccess() ? null : r.getErrors()[0].getMessage();
    }

    @IsTest
    static void ate15PorCentoNaoPassaPorAprovacao() {
        Test.startTest();
        Quote q = cotacao(15);
        Test.stopTest();
        System.assertEquals(15, ler(q.Id).Desconto_Maximo__c);
        System.assertEquals(0, pendentes(q.Id));
        System.assertEquals(null, apresentar(q.Id), 'até 15% apresenta direto');
    }

    @IsTest
    static void acimaDe15VaiSozinhaParaAprovacao() {
        Test.startTest();
        Quote q = cotacao(20);
        Test.stopTest();
        System.assertEquals(1, pendentes(q.Id), 'o Flow enviou para aprovação');
        System.assertEquals('Em revisão', ler(q.Id).Status);
        String erro = apresentar(q.Id);
        System.assert(erro != null && erro.contains('aprovação do diretor comercial'), erro);
    }

    @IsTest
    static void aprovadaApresentaESubirODescontoBarraDeNovo() {
        Test.startTest();
        Quote q = cotacao(20);
        Test.stopTest();
        ProcessInstanceWorkitem w = [SELECT Id FROM ProcessInstanceWorkitem WHERE ProcessInstance.TargetObjectId = :q.Id];
        Approval.ProcessWorkitemRequest req = new Approval.ProcessWorkitemRequest();
        req.setWorkitemId(w.Id);
        req.setAction('Approve');
        req.setComments('Aprovado no teste');
        System.assert(Approval.process(req).isSuccess());

        Quote depois = ler(q.Id);
        System.assertEquals('Aprovado', depois.Status);
        System.assertEquals(20, depois.Desconto_Aprovado_Ate__c);

        // subir para 25% depois de aprovada: a cotação não pode ser apresentada com o novo desconto
        QuoteLineItem item = [SELECT Id FROM QuoteLineItem WHERE QuoteId = :q.Id];
        item.Discount = 25;
        update item;
        System.assertNotEquals(null, apresentar(q.Id), '25% passa do que foi aprovado (20%)');

        // de volta aos 20% aprovados, apresenta
        item.Discount = 20;
        update item;
        System.assertEquals(null, apresentar(q.Id), 'aprovada, apresenta');

        // já apresentada, subir o desconto além do aprovado é barrado no próprio item
        item.Discount = 25;
        Database.SaveResult r = Database.update(item, false);
        System.assert(!r.isSuccess(), 'cotação apresentada não aceita desconto acima do aprovado');
    }

    @IsTest
    static void rejeitadaFicaRejeitada() {
        Test.startTest();
        Quote q = cotacao(30);
        Test.stopTest();
        ProcessInstanceWorkitem w = [SELECT Id FROM ProcessInstanceWorkitem WHERE ProcessInstance.TargetObjectId = :q.Id];
        Approval.ProcessWorkitemRequest req = new Approval.ProcessWorkitemRequest();
        req.setWorkitemId(w.Id);
        req.setAction('Reject');
        System.assert(Approval.process(req).isSuccess());
        System.assertEquals('Rejeitado', ler(q.Id).Status);
        System.assertNotEquals(null, apresentar(q.Id));
    }
}
