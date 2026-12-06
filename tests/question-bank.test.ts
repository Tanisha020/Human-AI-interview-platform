import assert from "node:assert/strict";
import test from "node:test";
import { chooseNextDifficulty, selectNextQuestion, type BankQuestion } from "../server/ai/question-bank";
const bank: BankQuestion[] = [
 {id:"dsa-arr-001",domain:"dsa",topic:"arrays",difficulty:"EASY",type:"CONCEPTUAL",question:"Easy?",reference_answer:"Yes",key_points:["A","B"],time_complexity:"O(1)",space_complexity:"O(1)",follow_ups:[]},
 {id:"dsa-arr-002",domain:"dsa",topic:"arrays",difficulty:"MEDIUM",type:"CODING",question:"Medium?",reference_answer:"Pointers",key_points:["A","B"],time_complexity:"O(n)",space_complexity:"O(1)",follow_ups:[]},
 {id:"dsa-arr-003",domain:"dsa",topic:"arrays",difficulty:"HARD",type:"CODING",question:"Hard?",reference_answer:"DP",key_points:["A","B"],time_complexity:"O(n)",space_complexity:"O(n)",follow_ups:[]},
];
test("two strong results increase difficulty",()=>assert.equal(chooseNextDifficulty("MEDIUM",[8,9]).difficulty,"HARD"));
test("two weak results decrease difficulty",()=>assert.equal(chooseNextDifficulty("MEDIUM",[3,4]).difficulty,"EASY"));
test("intermediate results preserve difficulty",()=>assert.equal(chooseNextDifficulty("MEDIUM",[6,7]).difficulty,"MEDIUM"));
test("question selector excludes already asked question",()=>assert.equal(selectNextQuestion({questions:bank,configuredDifficulty:"EASY",excludedQuestionIds:["dsa-arr-001"]}),null));
test("question selector respects difficulty/topic/type",()=>assert.equal(selectNextQuestion({questions:bank,configuredDifficulty:"MEDIUM",topic:"arrays",preferredType:"CODING"})?.question.id,"dsa-arr-002"));
