from reconcile import reconcile
day='2026-12-15'
def doc(n=2,official=True,**kw):
    return dict(city='kyiv',dates=[day],count=n,official=official,url='a',observed=day,**kw)
def check(*versions):
    return reconcile({i:v for i,v in enumerate(versions)},day)[0]
assert len(check([doc()],[doc()]))==1
assert not check([doc(1)],[doc(2)])
assert not check([doc(None)])
assert not check([doc(2,False,publisher='a',origin='npu')],[doc(2,False,publisher='b',origin='npu')])
assert check([doc(2,False,publisher='a',origin='a')],[doc(2,False,publisher='b',origin='b')])
assert check([doc(),doc(3)])['kyiv',day]['count']==3
assert not check([dict(doc(),dates=[])])
assert not check([dict(doc(),dates=['2027-01-01'])])
print('8 reconciliation checks passed')
from context import extract
from datetime import date
def parse(t):
    return extract(t,date(2027,1,1),{'грудня':12},['києві','києва'],'дрон|ракет')
assert parse('Вчора у Києві вдарив дрон. Загинули двоє людей.')==(['2026-12-31'],2)
assert parse('Позавчора у Дарницькому районі Києва влучила ракета. Три людини загинули.')==(['2026-12-30'],3)
assert parse('Сьогодні у Києві влучила ракета. У лікарні помер 45-річний чоловік.')[1]==1
for t in ['У Броварському районі області','У Броварському районі','Вчора','Загинула одна людина.','ДТП','Військовий','Попередньо']:
    assert parse('Сьогодні у Києві влучила ракета. '+t+' загинули двоє людей.')[1] is None,t
assert not check([doc(2,False,publisher='a',origin='a',sha='x')],[doc(2,False,publisher='b',origin='b',sha='x')])
report=('В Оболонському районі загинули семеро людей, ще 20 постраждали. '
        'Вчора війська атакували Київ ракетами. В Оболонському районі загинули семеро мешканців віком від 26 до 67 років. '
        'У Подільському районі пошкоджено будинок.')
assert parse(report)==(['2026-12-31'],7)
for bad in [report.replace('семеро','троє',1),report.replace('Оболонському','Броварському'),report+' Загинула дитина.']:
    assert parse(bad)[1] is None
assert check([doc(4)],[doc(5,regional=True)])['kyiv',day]['count']==4
assert not check([doc(5,regional=True)])
assert parse('У ніч проти 31 грудня у Києві влучила ракета. Загинула людина.')==([],None)
