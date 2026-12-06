import fs from "node:fs";
import path from "node:path";
export type BankDifficulty = "EASY" | "MEDIUM" | "HARD";
export type BankQuestion = { id:string; domain:string; topic:string; difficulty:BankDifficulty; type:"CONCEPTUAL"|"CODING"; question:string; reference_answer:string; key_points:string[]; time_complexity:string; space_complexity:string; follow_ups:string[]; function_signature?:string; test_cases?:{input:Record<string,unknown>;expected:unknown}[]; tags?:string[]; source?:string };
export type QuestionSelection = { question:BankQuestion; nextDifficulty:BankDifficulty; reason:string };
const DEFAULT_BANK_PATH=path.join(process.cwd(),"ml","dataset","dsa","questions.json");
let cachedQuestions:BankQuestion[]|null=null; let cachedMtime=0;
export function loadQuestionBank(filePath=DEFAULT_BANK_PATH):BankQuestion[]{
 const stat=fs.statSync(filePath);
 if(cachedQuestions&&cachedMtime===stat.mtimeMs&&filePath===DEFAULT_BANK_PATH)return cachedQuestions;
 const parsed:unknown=JSON.parse(fs.readFileSync(filePath,"utf8"));
 if(!Array.isArray(parsed))throw new Error("Question bank must contain a JSON array.");
 const questions=parsed as BankQuestion[]; const ids=new Set<string>();
 for(const q of questions){if(!q.id||!q.question?.trim()||!["EASY","MEDIUM","HARD"].includes(q.difficulty)||!q.topic||ids.has(q.id))throw new Error(`Invalid or duplicate question in bank: ${q.id||"unknown"}`);ids.add(q.id);}
 if(filePath===DEFAULT_BANK_PATH){cachedQuestions=questions;cachedMtime=stat.mtimeMs;} return questions;
}
export function chooseNextDifficulty(configured:BankDifficulty,recentScores:number[]){
 const recent=recentScores.slice(-2).filter(Number.isFinite);
 if(recent.length<2)return{difficulty:configured,reason:"Starting at the interview's configured difficulty."};
 const average=recent.reduce((a,b)=>a+b,0)/recent.length; const levels:BankDifficulty[]=["EASY","MEDIUM","HARD"]; const index=levels.indexOf(configured);
 if(average>=8&&index<2)return{difficulty:levels[index+1],reason:"Recent answers were strong; increasing difficulty."};
 if(average<5&&index>0)return{difficulty:levels[index-1],reason:"Recent answers need reinforcement; reducing difficulty."};
 return{difficulty:configured,reason:"Maintaining difficulty based on recent performance."};
}
export function selectNextQuestion(options:{questions?:BankQuestion[];configuredDifficulty:BankDifficulty;recentScores?:number[];topic?:string;excludedQuestionIds?:string[];preferredType?:"CONCEPTUAL"|"CODING"}):QuestionSelection|null{
 const questions=options.questions??loadQuestionBank(); const decision=chooseNextDifficulty(options.configuredDifficulty,options.recentScores??[]); const excluded=new Set(options.excludedQuestionIds??[]);
 const available=questions.filter(q=>q.domain==="dsa"&&q.difficulty===decision.difficulty&&(!options.topic||q.topic===options.topic)&&(!options.preferredType||q.type===options.preferredType)&&!excluded.has(q.id));
 if(!available.length)return null; const selected=[...available].sort((a,b)=>a.id.localeCompare(b.id))[0]; return{question:selected,nextDifficulty:decision.difficulty,reason:decision.reason};
}
export function resetQuestionBankCache(){cachedQuestions=null;cachedMtime=0;}

export function getBankQuestionByText(questionText: string): BankQuestion | null {
  const normalized = questionText.trim().toLowerCase();
  if (!normalized) return null;
  return loadQuestionBank().find((item) => item.question.trim().toLowerCase() === normalized) ?? null;
}
