
target datalayout = "e-m:o-i64:64-i128:128-n32:64-S128"
target triple = "arm64-apple-macosx27.0.0"


%Unit = type i1
%Bool = type i1
%Byte = type i8
%Word8 = type i8
%Word16 = type i16
%Word32 = type i32
%Word64 = type i64
%Word128 = type i128
%Char8 = type i8
%Char16 = type i16
%Char32 = type i32
%Int8 = type i8
%Int16 = type i16
%Int32 = type i32
%Int64 = type i64
%Int128 = type i128
%Nat8 = type i8
%Nat16 = type i16
%Nat32 = type i32
%Nat64 = type i64
%Nat128 = type i128
%Float16 = type half
%Float32 = type float
%Float64 = type double
%Fixed32 = type i32
%Fixed64 = type i64
%Size = type i64
%Str8 = type [0 x %Char8]
%Str16 = type [0 x %Char16]
%Str32 = type [0 x %Char32]
%__VA_List = type i8*
declare void @llvm.memcpy.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memmove.p0.p0.i32(i8*, i8*, i32, i1)
declare void @llvm.memset.p0.i32(i8*, i8, i32, i1)

declare i8* @llvm.stacksave()

declare void @llvm.stackrestore(i8*)


; MODULE: queueWord8

; -- print includes --
; -- end print includes --
; -- print imports 'queueWord8' --

; from import "builtin"

; end from import "builtin"

; from import "queue"
%queue_Queue = type {
	%Nat32,
	%Nat32,
	%Nat32,
	%Nat32
};

declare %Bool @queue_init(%queue_Queue* %q, %Nat32 %capacity)
declare void @queue_deinit(%queue_Queue* %q)
declare void @queue_clear(%queue_Queue* %q)
declare %Nat32 @queue_capacity(%queue_Queue* %q)
declare %Nat32 @queue_size(%queue_Queue* %q)
declare %Bool @queue_isEmpty(%queue_Queue* %q)
declare %Bool @queue_isFull(%queue_Queue* %q)
declare %Nat32 @queue_getPutPosition(%queue_Queue* %q)
declare %Nat32 @queue_getGetPosition(%queue_Queue* %q)

; end from import "queue"
; -- end print imports 'queueWord8' --
; -- strings --
; -- endstrings --
%queueWord8_QueueWord8 = type {
	%queue_Queue,
	[0 x %Word8]*
};

define %Bool @queueWord8_init(%queueWord8_QueueWord8* %q, [0 x %Word8]* %buf, %Nat32 %capacity) {
	br label %.temps
.start:
; if_0
	%1 = icmp eq [0 x %Word8]* %buf, null
	%2 = icmp eq %Nat32 %capacity, 0
	%3 = or %Bool %1, %2
	br %Bool %3 , label %then_0, label %endif_0
then_0:
	ret %Bool 0
	br label %endif_0
endif_0:
	%5 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 1
	store [0 x %Word8]* %buf, [0 x %Word8]** %5
	%6 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%7 = call %Bool @queue_init(%queue_Queue* %6, %Nat32 %capacity)
	ret %Bool %7
.temps:
	br label %.start
}

define void @queueWord8_deinit(%queueWord8_QueueWord8* %q) {
	%1 = alloca i8*
	%2 = call i8* @llvm.stacksave() 
	store i8* %2, i8** %1
	br label %.temps
.start:
	%3 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%4 = call %Nat32 @queue_capacity(%queue_Queue* %3)
	%5 = zext %Nat32 %4 to %Size
	%6 = mul %Size %5, 1
	%7 = mul %Size %5, 1
	%8 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 1
	%9 = load [0 x %Word8]*, [0 x %Word8]** %8
	%10 = bitcast [0 x %Word8]* %9 to [0 x %Word8]*
	%11 = mul %Size %5, 1
	%12 = mul %Size %5, 1
	%13 = mul %Size %5, 1
	%14 = mul %Size %5, 1
	%15 = trunc %Size %14 to %Nat32
	%16 = bitcast [0 x %Word8]* %10 to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %16, i8 0, %Nat32 %15, i1 0)
	%17 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	call void @queue_deinit(%queue_Queue* %17)
	%18 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 1
	store [0 x %Word8]* null, [0 x %Word8]** %18
	%19 = load i8*, i8** %1
	call void @llvm.stackrestore(i8* %19)
	ret void
.temps:
	br label %.start
}

define %Nat32 @queueWord8_capacity(%queueWord8_QueueWord8* %q) {
	br label %.temps
.start:
	%1 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_capacity(%queue_Queue* %1)
	ret %Nat32 %2
.temps:
	br label %.start
}

define %Nat32 @queueWord8_size(%queueWord8_QueueWord8* %q) {
	br label %.temps
.start:
	%1 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%2 = call %Nat32 @queue_size(%queue_Queue* %1)
	ret %Nat32 %2
.temps:
	br label %.start
}

define %Bool @queueWord8_isFull(%queueWord8_QueueWord8* %q) {
	br label %.temps
.start:
	%1 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isFull(%queue_Queue* %1)
	ret %Bool %2
.temps:
	br label %.start
}

define %Bool @queueWord8_isEmpty(%queueWord8_QueueWord8* %q) {
	br label %.temps
.start:
	%1 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isEmpty(%queue_Queue* %1)
	ret %Bool %2
.temps:
	br label %.start
}

define %Bool @queueWord8_put(%queueWord8_QueueWord8* %q, %Word8 %b) {
	br label %.temps
.start:
; if_0
	%1 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isFull(%queue_Queue* %1)
	br %Bool %2 , label %then_0, label %endif_0
then_0:
	ret %Bool 0
	br label %endif_0
endif_0:
	%4 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%5 = call %Nat32 @queue_getPutPosition(%queue_Queue* %4)
	%6 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 1
	%7 = load [0 x %Word8]*, [0 x %Word8]** %6
	%8 = bitcast %Nat32 %5 to %Nat32
	%9 = getelementptr [0 x %Word8], [0 x %Word8]* %7, %Int32 0, %Nat32 %8
	store %Word8 %b, %Word8* %9
	ret %Bool 1
.temps:
	br label %.start
}

define %Bool @queueWord8_get(%queueWord8_QueueWord8* %q, %Word8* %b) {
	br label %.temps
.start:
; if_0
	%1 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%2 = call %Bool @queue_isEmpty(%queue_Queue* %1)
	br %Bool %2 , label %then_0, label %endif_0
then_0:
	ret %Bool 0
	br label %endif_0
endif_0:
	%4 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%5 = call %Nat32 @queue_getGetPosition(%queue_Queue* %4)
	%6 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 1
	%7 = load [0 x %Word8]*, [0 x %Word8]** %6
	%8 = bitcast %Nat32 %5 to %Nat32
	%9 = getelementptr [0 x %Word8], [0 x %Word8]* %7, %Int32 0, %Nat32 %8
	%10 = load %Word8, %Word8* %9
	store %Word8 %10, %Word8* %b
	ret %Bool 1
.temps:
	br label %.start
}

define %Nat32 @queueWord8_read(%queueWord8_QueueWord8* %q, [0 x %Word8]* %data, %Nat32 %len) {
	%n = alloca %Nat32, align 4
	%x = alloca %Word8, align 1
	br label %.temps
.start:
	store %Nat32 0, %Nat32* %n
; while_1
	br label %again_1
again_1:
	%1 = load %Nat32, %Nat32* %n
	%2 = icmp ult %Nat32 %1, %len
	br %Bool %2 , label %body_1, label %break_1
body_1:
	store %Word8 0, %Word8* %x
; if_0
	%3 = call %Bool @queueWord8_get(%queueWord8_QueueWord8* %q, %Word8* %x)
	%4 = xor %Bool %3, 1
	br %Bool %4 , label %then_0, label %endif_0
then_0:
	br label %break_1
	br label %endif_0
endif_0:
	%6 = load %Nat32, %Nat32* %n
	%7 = bitcast %Nat32 %6 to %Nat32
	%8 = getelementptr [0 x %Word8], [0 x %Word8]* %data, %Int32 0, %Nat32 %7
	%9 = load %Word8, %Word8* %x
	store %Word8 %9, %Word8* %8
	%10 = load %Nat32, %Nat32* %n
	%11 = add %Nat32 %10, 1
	store %Nat32 %11, %Nat32* %n
	br label %again_1
break_1:
	%12 = load %Nat32, %Nat32* %n
	ret %Nat32 %12
.temps:
	br label %.start
}

define %Nat32 @queueWord8_write(%queueWord8_QueueWord8* %q, [0 x %Word8]* %data, %Nat32 %len) {
	%n = alloca %Nat32, align 4
	br label %.temps
.start:
	store %Nat32 0, %Nat32* %n
; while_1
	br label %again_1
again_1:
	%1 = load %Nat32, %Nat32* %n
	%2 = icmp ult %Nat32 %1, %len
	br %Bool %2 , label %body_1, label %break_1
body_1:
	%3 = load %Nat32, %Nat32* %n
	%4 = bitcast %Nat32 %3 to %Nat32
	%5 = getelementptr [0 x %Word8], [0 x %Word8]* %data, %Int32 0, %Nat32 %4
	%6 = load %Word8, %Word8* %5
; if_0
	%7 = call %Bool @queueWord8_put(%queueWord8_QueueWord8* %q, %Word8 %6)
	%8 = xor %Bool %7, 1
	br %Bool %8 , label %then_0, label %endif_0
then_0:
	br label %break_1
	br label %endif_0
endif_0:
	%10 = load %Nat32, %Nat32* %n
	%11 = add %Nat32 %10, 1
	store %Nat32 %11, %Nat32* %n
	br label %again_1
break_1:
	%12 = load %Nat32, %Nat32* %n
	ret %Nat32 %12
.temps:
	br label %.start
}

define void @queueWord8_clear(%queueWord8_QueueWord8* %q) {
	%1 = alloca i8*
	%2 = call i8* @llvm.stacksave() 
	store i8* %2, i8** %1
	br label %.temps
.start:
	%3 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	%4 = call %Nat32 @queue_capacity(%queue_Queue* %3)
	%5 = zext %Nat32 %4 to %Size
	%6 = mul %Size %5, 1
	%7 = mul %Size %5, 1
	%8 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 1
	%9 = load [0 x %Word8]*, [0 x %Word8]** %8
	%10 = bitcast [0 x %Word8]* %9 to [0 x %Word8]*
	%11 = mul %Size %5, 1
	%12 = mul %Size %5, 1
	%13 = mul %Size %5, 1
	%14 = mul %Size %5, 1
	%15 = trunc %Size %14 to %Nat32
	%16 = bitcast [0 x %Word8]* %10 to i8*
	call void (i8*, i8, i32, i1) @llvm.memset.p0.i32(i8* %16, i8 0, %Nat32 %15, i1 0)
	%17 = getelementptr %queueWord8_QueueWord8, %queueWord8_QueueWord8* %q, %Int32 0, %Int32 0
	call void @queue_clear(%queue_Queue* %17)
	%18 = load i8*, i8** %1
	call void @llvm.stackrestore(i8* %18)
	ret void
.temps:
	br label %.start
}


