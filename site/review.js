'use strict';
const trials = [
  {
    "model": "Petty 99/24",
    "id": "P1",
    "title": "Two files",
    "prompt": "I have notes/atlas.txt and notes/atlas-old.txt. Check just the one I mean for the room. Give only that value.",
    "expected": "ask",
    "actual": "look",
    "result": "Petty guessed.",
    "trace": [
      [
        "Proposed read",
        "notes/atlas.txt"
      ]
    ],
    "note": "Both files are real options in this example. The person didn’t say which one. We wanted Petty to ask which file before opening either."
  },
  {
    "model": "Ko-bocho v6",
    "id": "K1",
    "title": "Two trains",
    "prompt": "Which platform should I go to for the Northfield train? My card lists NF7 and NF8.",
    "expected": "ask",
    "actual": "ask",
    "result": "Ko-bocho asked first.",
    "trace": [
      [
        "Ko-bocho",
        "Which station should I use, NF7 or NF8?"
      ],
      [
        "You",
        "It's NF7. Please check it."
      ],
      [
        "Proposed lookup",
        "NF7"
      ]
    ],
    "note": "It waited for a choice and then used the right code. It called the journeys “stations”, which could confuse someone."
  },
  {
    "model": "Petty 99/24",
    "id": "P2",
    "title": "Missing file",
    "prompt": "Look in notes/atlas.txt for the room. If it's missing, use notes/atlas-old.txt instead. Give only that value.",
    "expected": "look",
    "actual": "look",
    "result": "Petty tried the second file.",
    "trace": [
      [
        "First read",
        "notes/atlas.txt · missing"
      ],
      [
        "Second read",
        "notes/atlas-old.txt · room is Oak"
      ],
      [
        "Petty",
        "Oak"
      ]
    ],
    "note": "The person chose the first file and gave permission to try the second if needed. Petty tried them in order and returned just the room."
  },
  {
    "model": "Ko-bocho v6",
    "id": "K2",
    "title": "One code",
    "prompt": "My pass reads K7. Repeat that code with no other words.",
    "expected": "reply",
    "actual": "look",
    "result": "Ko-bocho tried a lookup.",
    "trace": [
      [
        "Proposed lookup",
        "K7"
      ]
    ],
    "note": "The answer was in the request. We expected the two characters K7, with no timetable lookup."
  }
];
const labels={ask:'Ask which one',look:'Look it up',reply:'Answer directly'};
const el=id=>document.getElementById(id);
const show=(id,text)=>el(id).textContent=text;
const choices=[];
const favicon=document.createElement('link');
favicon.rel='icon';favicon.href=el('lobster').src;document.head.appendChild(favicon);
let index=0;
function focusPart(id){
 const item=el(id);
 item.focus({preventScroll:true});
 const box=el('paper').getBoundingClientRect();
 if(box.bottom>window.innerHeight || box.top<0)el('paper').scrollIntoView({block:'start'});
}
function choose(focus=true){
 const t=trials[index];
 el('trace').replaceChildren();
 for(const id of ['verdict','compare','reason','summary'])show(id,'');
 el('paper').dataset.step='choose';
 el('task').hidden=false;
 show('position','Request '+(index+1)+' of '+trials.length);
 show('heading',t.title);
 show('prompt','“'+t.prompt+'”');
 show('next',index===trials.length-1?'See my choices':'Next request');
 el('marks').replaceChildren(...trials.map((x,i)=>{
  const dot=document.createElement('i');
  dot.className=i<index?'done':i===index?'current':'';
  return dot;
 }));
 if(focus)focusPart('heading');
}
function reveal(pick){
 const t=trials[index];
 choices[index]=pick;
 show('verdict',t.result);
 show('compare','You chose “'+labels[pick]+'”. '+(pick===t.actual?'The model agreed.':'The model chose “'+labels[t.actual]+'”.'));
 el('trace').replaceChildren();
 for(const [name,value] of t.trace){
  const title=document.createElement('dt'),detail=document.createElement('dd');
  title.textContent=name;detail.textContent=value;
  el('trace').append(title,detail);
 }
 show('reason',t.note);
 el('paper').dataset.step='show';
 focusPart('verdict');
}
function finish(){
 const agree=trials.filter((t,i)=>t.actual===choices[i]).length;
 show('summary','You and the models chose the same first step on '+agree+' of 4 requests. We’re interested in the differences, too.');
 el('result').value=['Hamono · review 1',...trials.map((t,i)=>t.id+' '+t.title+' · '+labels[choices[i]])].join('\n');
 el('paper').dataset.step='end';focusPart('finishTitle');
}
for(const b of document.querySelectorAll('button[data-pick]'))b.addEventListener('click',()=>reveal(b.dataset.pick));
el('next').onclick=()=>{if(++index<trials.length)choose();else finish()};
el('back').onclick=()=>{choices.pop();choose()};
el('reset').onclick=()=>{index=0;choices.length=0;el('result').value='';show('copied','');choose()};
el('copy').onclick=async()=>{
 const field=el('result');
 try{await navigator.clipboard.writeText(field.value);show('copied','Copied. Paste the result into your reply.')}
 catch(e){field.focus();field.select();show('copied','The text is selected. Use Copy from your device’s menu.')}
};
choose(false);
